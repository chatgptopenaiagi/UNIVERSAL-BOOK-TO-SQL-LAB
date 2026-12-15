"""Run one local Docling converter in its own interpreter. All inputs are local files."""
import json
import logging
import shutil
import subprocess
from pathlib import Path
import sys
import threading
import time

MIB = 1024 ** 2


def deny_network():
    attempts = []
    def guard(event, args):
        if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
            attempts.append(event)
            raise PermissionError("Offline Docling worker blocked " + event)
    sys.addaudithook(guard)
    return attempts


def converter(config, device, visual):
    from docling.datamodel.accelerator_options import AcceleratorOptions
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import (
        LayoutObjectDetectionOptions, PdfPipelineOptions, RapidOcrOptions, VlmConvertOptions,
        VlmPipelineOptions,
    )
    from docling.datamodel.object_detection_engine_options import TransformersObjectDetectionEngineOptions
    from docling.datamodel.vlm_engine_options import TransformersVlmEngineOptions
    from docling.datamodel.settings import settings
    from docling.document_converter import DocumentConverter, ImageFormatOption, PdfFormatOption
    from docling.pipeline.standard_pdf_pipeline import StandardPdfPipeline
    from docling.pipeline.vlm_pipeline import VlmPipeline
    settings.perf.page_batch_size = 1 if visual else config["layout_batch_size"]
    common = dict(artifacts_path=Path(config["models"]), enable_remote_services=False,
                  accelerator_options=AcceleratorOptions(device=device, num_threads=config["threads"]))
    if visual:
        engine = TransformersVlmEngineOptions(device=device, compile_model=False, load_in_8bit=False,
                      torch_dtype="bfloat16" if device == "cuda" else "float32", trust_remote_code=False)
        vlm = VlmConvertOptions.from_preset("granite_docling", engine_options=engine)
        vlm.model_spec.max_new_tokens = config["vlm_max_tokens"]
        options = VlmPipelineOptions(**common, vlm_options=vlm)
        pipeline = VlmPipeline
    else:
        ocr = RapidOcrOptions(backend="torch", lang=["latin"], force_full_page_ocr=config["force_ocr"])
        layout = LayoutObjectDetectionOptions.from_preset("layout_heron_default",
                        engine_options=TransformersObjectDetectionEngineOptions(compile_model=False))
        options = PdfPipelineOptions(**common, do_ocr=True, do_table_structure=True,
                    ocr_batch_size=config["ocr_batch_size"], layout_batch_size=config["layout_batch_size"],
                    ocr_options=ocr, layout_options=layout)
        pipeline = StandardPdfPipeline
    args = dict(pipeline_cls=pipeline, pipeline_options=options)
    return DocumentConverter(allowed_formats=[InputFormat.PDF, InputFormat.IMAGE, InputFormat.DOCX, InputFormat.EPUB],
            format_options={InputFormat.PDF: PdfFormatOption(**args), InputFormat.IMAGE: ImageFormatOption(**args)})


def projection(doc):
    from docling_core.types.doc import TableItem
    rows = []
    for item, _level in doc.iterate_items():
        page = str(item.prov[0].page_no) if item.prov else "1"
        text = item.export_to_markdown(doc=doc) if isinstance(item, TableItem) else getattr(item, "text", "")
        if text.strip():
            rows.append(dict(book="document", chapter=page, locator=item.self_ref, role=item.label.value, text=text))
    if not rows:
        raise ValueError("Docling produced no reading units")
    return rows


def run(cfg, source, out, device, repeats, attempts):
    import torch
    from filelock import FileLock
    from contextlib import nullcontext
    import importlib.metadata as md
    cuda = device == "cuda"
    visual = cfg["mode"] == "granite"
    torch.set_num_threads(cfg["threads"])
    if cuda and not torch.cuda.is_available():
        raise MemoryFallback("CUDA is unavailable")
    lock = FileLock(Path(cfg["runtime"]) / "gpu.lock", timeout=600) if cuda else nullcontext()
    with lock:
        metrics = dict(device=device, mode=cfg["mode"], source=source.name, timings_seconds=[],
                       torch=torch.__version__, docling=md.version("docling"), rapidocr=md.version("rapidocr"),
                       torch_cuda=torch.version.cuda, cudnn=torch.backends.cudnn.version() if cuda else None, stage_devices={})
        stop = threading.Event()
        sampler = None
        board_monitor = None
        board_log = None
        if cuda:
            free, total = torch.cuda.mem_get_info()
            metrics.update(gpu=torch.cuda.get_device_name(), free_before_mib=round(free/MIB),
                           device_used_peak_mib=round((total-free)/MIB))
            if free < cfg["min_free_mib"] * MIB:
                raise MemoryFallback(f"Only {free//MIB} MiB free, minimum is {cfg['min_free_mib']} MiB")
            torch.cuda.reset_peak_memory_stats()
            def sample():
                while not stop.wait(0.1):
                    available, size = torch.cuda.mem_get_info()
                    metrics["device_used_peak_mib"] = max(metrics["device_used_peak_mib"], round((size-available)/MIB))
            sampler = threading.Thread(target=sample, daemon=True)
            sampler.start()
            smi = shutil.which("nvidia-smi")
            if smi:
                board_log = (out/"nvidia-smi.csv").open("w+b")
                target = str(getattr(torch.cuda.get_device_properties(0), "uuid", None) or "0")
                if len(target) == 36 and target.count("-") == 4:
                    target = "GPU-" + target
                try:
                    board_monitor = subprocess.Popen([smi, "-i", target, "--query-gpu=memory.used",
                        "--format=csv,noheader,nounits", "-lms", "200"], stdout=board_log,
                        stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                except OSError as error:
                    logging.warning("NVIDIA board sampling unavailable: %s", error)
        # Observe executed modules; a selected accelerator by itself is insufficient evidence.
        def observe(module, args, output):
            path = type(module).__module__
            stage = next((name for prefix, name in (("rapidocr.", "ocr"), ("docling_ibm_models.tableformer", "table"),
                          ("transformers.models.rt_detr", "layout"), ("transformers.models.idefics3", "granite"),
                          ("transformers.models.smolvlm", "granite")) if path.startswith(prefix)), None)
            if stage and stage not in metrics["stage_devices"]:
                param = next(module.parameters(), None)
                if param is not None:
                    metrics["stage_devices"][stage] = str(param.device)
        hook = torch.nn.modules.module.register_module_forward_hook(observe)
        try:
            conv = converter(cfg, device, visual)
            for i in range(repeats):
                start = time.perf_counter()
                result = conv.convert(source, raises_on_error=True)
                if cuda:
                    torch.cuda.synchronize()
                metrics["timings_seconds"].append(time.perf_counter()-start)
                if result.status.value != "success":
                    raise RuntimeError(f"Docling returned {result.status}: {result.errors}")
                if i == 0:
                    hook.remove()
                    if visual:
                        metrics["generation"] = [
                            dict(page=p.page_no, tokens=p.predictions.vlm_response.num_tokens,
                                 stop=p.predictions.vlm_response.stop_reason.value) for p in result.pages
                            if p.predictions.vlm_response is not None]
                        if any(p["stop"] == "length" for p in metrics["generation"]):
                            raise ValueError("Granite reached the page token limit. Increase vlm_max_tokens and retry.")
                    document = result.document
                    rows = projection(document)
                    (out/"reading.md").write_text(document.export_to_markdown(), encoding="utf-8")
                    document.save_as_json(out/"docling.json")
                    (out/"passages.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
                    metrics.update(pages=len(document.pages), tables=len(document.tables), passages=len(rows))
            if cuda:
                metrics.update(allocated_peak_mib=round(torch.cuda.max_memory_allocated()/MIB, 1),
                               reserved_peak_mib=round(torch.cuda.max_memory_reserved()/MIB, 1))
        finally:
            hook.remove()
            stop.set()
            if sampler:
                sampler.join()
            if board_monitor is not None:
                board_monitor.terminate()
                board_monitor.wait()
            if board_log is not None:
                board_log.seek(0)
                samples = [int(line.strip()) for line in board_log if line.strip().isdigit()]
                board_log.close()
                if samples:
                    metrics.update(board_peak_mib=max(samples), board_baseline_mib=samples[0],
                                   board_samples=len(samples))
        metrics["blocked_network_attempts"] = list(attempts)
        (out/"docling-run.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
        print(json.dumps(metrics), file=sys.stderr, flush=True)


class MemoryFallback(Exception):
    pass


if __name__ == "__main__":
    attempts = deny_network()
    config_file, src, dest, device, repeats = sys.argv[1:]
    config = json.loads(Path(config_file).read_bytes())
    logging.basicConfig(level=logging.INFO)
    try:
        run(config, Path(src), Path(dest), device, int(repeats), attempts)
    except Exception as exc:
        # Docling can propagate allocator errors through a pipeline-stage exception.
        if device == "cuda" and (isinstance(exc, MemoryFallback) or "cuda out of memory" in str(exc).lower()
                                or "cuda error: out of memory" in str(exc).lower()
                                or type(exc).__name__ in {"OutOfMemoryError", "AcceleratorOutOfMemoryError"}):
            (Path(dest)/"fallback.json").write_text(json.dumps({"reason": str(exc)}), encoding="utf-8")
            print("CPU fallback requested:", exc, file=sys.stderr)
            sys.exit(75)
        raise

