"""Bridge the universal importer and the optional, isolated offline Docling environment."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from .model import Document
from .paths import home

PROFILE = Path(__file__).with_name("docling_profile.json")
WORKER = Path(__file__).with_name("docling_worker.py")
OUTPUTS = ("docling.json", "reading.md", "docling-run.json")


def default_runtime(prepare=False):
    checkout = Path(__file__).resolve().parents[1]
    if home() == checkout/".work" and (checkout/"pyproject.toml").is_file():
        return home()/"dg"
    from .installer import Manager
    from .installer_io import inside
    manager = Manager()
    if prepare:
        manager.prepare(12 * 1024**3)
    return inside(manager.root, "e/dg")


def settings(profile=None, **overrides):
    cfg = json.loads(PROFILE.read_bytes())
    if profile:
        custom = json.loads(Path(profile).read_bytes())
        unknown = set(custom) - (set(cfg) | {"runtime"})
        if unknown:
            raise ValueError(f"Unknown Docling settings: {sorted(unknown)}")
        cfg.update(custom)
    cfg.update({k:v for k,v in overrides.items() if v is not None})
    runtime = Path(cfg["runtime"]).expanduser() if "runtime" in cfg else default_runtime()
    if not runtime.is_absolute() and profile:
        runtime = Path(profile).resolve().parent / runtime
    runtime = runtime.resolve()
    for key, limit in (("ocr_batch_size", 32), ("layout_batch_size", 32), ("threads", 64),
                       ("vlm_concurrency", 1), ("vlm_max_tokens", 8192), ("min_free_mib", 1048576)):
        if type(cfg[key]) is not int or not 1 <= cfg[key] <= limit:
            raise ValueError(f"Docling {key} must be an integer between 1 and {limit}")
    if cfg["device"] not in {"cpu", "cuda"} or cfg["mode"] not in {"standard", "granite"} or type(cfg["force_ocr"]) is not bool:
        raise ValueError("Invalid Docling device, mode or OCR setting")
    cfg.update(runtime=str(runtime), models=str(runtime/"models"))
    return cfg


def execute(source, out, cfg, repeats=1):
    if not 1 <= repeats <= 20:
        raise ValueError("Expected 1 to 20 timed conversions")
    source, out = Path(source).resolve(), Path(out).resolve()
    runtime = Path(cfg["runtime"])
    python = runtime / "env" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.is_file() or not (Path(cfg["models"])/"models.json").is_file():
        raise ValueError(f"Prepare the isolated Docling environment and model cache in {runtime} first.")
    if source.suffix.lower() not in {".pdf",".png",".jpg",".jpeg",".docx",".epub"}:
        raise ValueError("Select PDF, PNG, JPEG, EPUB or DOCX for Docling extraction")
    native = source.suffix.lower() in {".docx", ".epub"}
    if cfg["mode"] == "granite" and native:
        raise ValueError("Granite needs rendered pages. Choose standard for EPUB and DOCX.")
    out.mkdir(exist_ok=True, parents=True)
    env = os.environ.copy()
    for name in ("HF_TOKEN","HUGGING_FACE_HUB_TOKEN","HF_API_TOKEN"):
        env.pop(name, None)
    for var, folder in {"TEMP":"tmp","TMP":"tmp","TMPDIR":"tmp","HF_HOME":"hf","TORCH_HOME":"torch",
                        "CUDA_CACHE_PATH":"cuda","MPLCONFIGDIR":"mpl","XDG_CACHE_HOME":"cache",
                        "DOCLING_CACHE_DIR":"docling","TORCHINDUCTOR_CACHE_DIR":"inductor",
                        "HF_MODULES_CACHE":"modules"}.items():
        path = runtime / folder
        path.mkdir(exist_ok=True, parents=True)
        env[var] = str(path)
    env.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1",
               HF_HUB_DISABLE_IMPLICIT_TOKEN="1", HF_HUB_DISABLE_XET="1", USE_HUB_KERNELS="NO", TOKENIZERS_PARALLELISM="false", DO_NOT_TRACK="1")
    from .docling_models import verify
    verify(Path(cfg["models"]))
    requested = cfg["device"]
    device = "cpu" if native else requested
    fallback = None
    with tempfile.TemporaryDirectory(dir=runtime/"tmp") as work:
        env["HF_HOME"] = str(Path(work)/"hf")
        env["HF_HUB_CACHE"] = str(Path(work)/"hf/hub")
        env["HUGGINGFACE_HUB_CACHE"] = env["HF_HUB_CACHE"]
        config = Path(work)/"options.json"
        config.write_text(json.dumps(cfg), encoding="utf-8")
        for attempt in range(2):
            if device == "cpu":
                env["CUDA_VISIBLE_DEVICES"] = ""
            # A separate process releases all GPU allocations before a CPU retry.
            with (out/"worker.log").open("a", encoding="utf-8") as log:
                print(f"Docling {cfg['mode']} on {device}: {source.name}", file=sys.stderr, flush=True)
                command = [str(python), "-I", "-B", "-X", "utf8", str(WORKER), str(config), str(source),
                           str(out), device, str(repeats)]
                with subprocess.Popen(command, env=env, cwd=work, stdout=subprocess.PIPE,
                                      stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace") as result:
                    for line in result.stdout:
                        log.write(line)
                        log.flush()
                        print(line.rstrip(), file=sys.stderr, flush=True)
                    result.wait()
            if result.returncode == 0:
                break
            if result.returncode == 75 and device == "cuda" and attempt == 0:
                fallback = json.loads((out/"fallback.json").read_bytes())["reason"]
                print("Retrying on CPU:", fallback, file=sys.stderr, flush=True)
                device = "cpu"
                continue
            tail = (out/"worker.log").read_text(encoding="utf-8", errors="replace")[-3500:]
            raise ValueError(f"Docling {device} worker exited {result.returncode}\n{tail}")
    record = json.loads((out/"docling-run.json").read_bytes())
    record.update(requested_device=requested, fallback=fallback, native_structure=native,
                  ocr_batch_size=cfg["ocr_batch_size"], layout_batch_size=cfg["layout_batch_size"],
                  vlm_concurrency=cfg["vlm_concurrency"], threads=cfg["threads"])
    (out/"docling-run.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    return record


def extract(data, fmt, cfg):
    tmp = Path(cfg["runtime"])/"tmp"
    if not tmp.is_dir():
        raise ValueError(f"Prepare the isolated Docling environment in {cfg['runtime']} first.")
    with tempfile.TemporaryDirectory(dir=tmp) as work:
        base = Path(work)
        source = base/("source."+fmt)
        source.write_bytes(data)
        record = execute(source, base/"result", cfg)
        doc = Document()
        for row in json.loads((base/"result/passages.json").read_bytes()):
            doc.add(**row)
        doc.observations.append(dict(kind="docling-reading-projection", mode=record["mode"], device=record["device"]))
        return doc, {name:(base/"result"/name).read_bytes() for name in OUTPUTS}

