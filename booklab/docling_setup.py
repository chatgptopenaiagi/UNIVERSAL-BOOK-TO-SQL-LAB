"""Explicit Windows setup for the optional local Docling runtime. Run from the GUI or as a module."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import venv

from .docling_intelligence import default_runtime, execute, settings
from .docling_models import acquire
from .installer_io import atomic, inside

WHEEL_INDEX = "https://download-r2.pytorch.org/whl/cu130/"
WHEELS = {
    "torch-2.14.1%2Bcu130-cp312-cp312-win_amd64.whl": "0a09031e93632d14ef49553acd6211ece3ae9cdc0969a369b8c24e3cc4d15be9",
    "torchvision-0.29.1%2Bcu130-cp312-cp312-win_amd64.whl": "14d3195e5e657fef46d08de0d3470da03a983fa383d8aa279e36e47e95d991c6",
}
VERSIONS = {"torch": "2.14.1+cu130", "torchvision": "0.29.1+cu130", "docling": "2.159.0",
            "rapidocr":"3.10.1", "transformers":"5.27.1"}
MARK = "UBSL Docling environment"


@contextmanager
def install_lock(root):
    import msvcrt
    with inside(root, "setup.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            raise ValueError("A Docling setup is already running") from exc
        try:
            yield
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


def prepare():
    if os.name != "nt" or sys.version_info[:2] != (3,12) or struct.calcsize("P") != 8:
        raise ValueError("Automatic CUDA setup requires the Windows x64 CPython 3.12 laboratory.")
    root = default_runtime(prepare=True)
    from .installer_lengths import enforce, longest
    projected = root/"env/Lib/site-packages"
    candidates = [
        projected/"torch-2.14.1+cu130.dist-info/licenses/third_party/flash-attention/third_party/aiter/3rdparty/composable_kernel/docs/license.rst",
        projected/"numpy.libs/libscipy_openblas64_-4e39871015dc1470c682dc512497ee22.dll",
        root/"models/docling-project--docling-models/model_artifacts/tableformer/accurate/tableformer_accurate.safetensors",
    ]
    enforce(root, {"docling-gpu":longest(candidates)})
    root.mkdir(exist_ok=True, parents=True)
    marker = inside(root, "docling-gpu-owner")
    if marker.exists():
        if marker.read_text(encoding="utf-8").strip() != MARK:
            raise ValueError("Choose an installation directory owned by this laboratory")
    elif any(root.iterdir()):
        raise ValueError(f"Refusing to modify a pre-existing directory: {root}")
    else:
        marker.write_text(MARK, encoding="utf-8")
    with install_lock(root):
        env_dir = inside(root, "env")
        tmp = inside(root, "tmp")
        cache = inside(root, "cache")
        tmp.mkdir(exist_ok=True)
        cache.mkdir(exist_ok=True)
        # Keep child installers and venv bootstrap files in the application-owned store.
        os.environ.update(TEMP=str(tmp), TMP=str(tmp), TMPDIR=str(tmp), UV_CACHE_DIR=str(cache),
                          UV_LINK_MODE="copy", UV_PYTHON_DOWNLOADS="never", PIP_CACHE_DIR=str(cache),
                          PIP_CONFIG_FILE=os.devnull, PIP_DISABLE_PIP_VERSION_CHECK="1")
        for key in ("UV_INDEX", "UV_INDEX_URL", "UV_EXTRA_INDEX_URL", "UV_FIND_LINKS",
                    "PIP_EXTRA_INDEX_URL", "PIP_FIND_LINKS", "PIP_TRUSTED_HOST"):
            os.environ.pop(key, None)
        python = inside(root, "env/Scripts/python.exe")
        uv = shutil.which("uv")
        if not python.is_file():
            if uv:
                subprocess.run([uv, "--no-config", "venv", "--python", sys._base_executable, env_dir], check=True)
            else:
                venv.EnvBuilder(with_pip=True).create(env_dir)
        inspect = ("from importlib.metadata import distributions;import json;"
                   "print(json.dumps({d.metadata['Name'].lower():d.version for d in distributions()}))")
        installed = json.loads(subprocess.check_output([python, "-I", "-B", "-c", inspect]))
        if any(pkg in installed and installed[pkg] != VERSIONS[pkg] for pkg in ("torch", "torchvision")):
            raise ValueError("This environment contains a different PyTorch build; it was preserved.")
        if not uv and "pip" not in installed:
            subprocess.run([python, "-I", "-m", "ensurepip"], check=True)
        check = ([uv, "--no-config", "pip", "check", "--python", python] if uv else
                 [python, "-I", "-m", "pip", "--isolated", "check"])
        complete = all(installed.get(k)==v for k,v in VERSIONS.items())
        if not complete or subprocess.run(check).returncode:
            packages = []
            for wheel, sha in WHEELS.items():
                name = wheel.split("-", 1)[0]
                packages.append(f"{name}=={VERSIONS[name]}" if name in installed else WHEEL_INDEX + wheel + "#sha256=" + sha)
            packages.extend(f"{k}=={v}" for k,v in VERSIONS.items() if k not in ("torch","torchvision"))
            command = ([uv, "--no-config", "pip", "install", "--python", python, "--default-index"] if uv else
                       [python, "-I", "-m", "pip", "--isolated", "install", "--cache-dir", cache, "--index-url"])
            subprocess.run([*command, "https://pypi.org/simple", *packages], check=True)
            subprocess.run(check, check=True)
        print("Verifying and caching Docling models", flush=True)
        acquire(inside(root, "models"))
        verify_setup(root)
        print("Prepared local Docling environment:", root, flush=True)


def verify_setup(root):
    from PIL import Image, ImageDraw, ImageFont
    import reportlab
    import tempfile
    with tempfile.TemporaryDirectory(dir=root/"tmp") as tmp:
        folder = Path(tmp)
        page = Image.new("RGB", (850, 150), "white")
        font = ImageFont.truetype(str(Path(reportlab.__file__).parent/"fonts/Vera.ttf"), 42)
        ImageDraw.Draw(page).text((25, 30), "Reading sample", font=font, fill="black")
        source = folder/"probe.png"
        page.save(source)
        cfg = settings(runtime=str(root))
        metrics = execute(source, folder/"result", cfg)
        text = (folder/"result/reading.md").read_text(encoding="utf-8").lower()
        if "sample" not in text or "ocr" not in metrics["stage_devices"]:
            raise ValueError("Docling OCR verification did not recognize the test image")
        atomic(root/"verified.json", metrics)
        print("Functional OCR verification passed on", metrics["device"], flush=True)


if __name__ == "__main__":
    prepare()

