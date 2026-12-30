import importlib.util
import logging
import re
import urllib.request
from pathlib import Path
from typing import Any

from constants.settings import settings
from system.paths import repo_root

LOGGER = logging.getLogger(__name__)

INDIC_ONNX_SUPPORTED_LANGUAGES = frozenset({"hi", "ta", "te", "ml", "kn"})
_INDIC_ONNX_REPO_RAW = "https://huggingface.co/harshitv804/Indic-Transliterate/raw/main"
_INDIC_ONNX_REPO_RESOLVE = (
    "https://huggingface.co/harshitv804/Indic-Transliterate/resolve/main"
)
INDIC_ONNX_FILES = (
    ("onnx_inference.py", f"{_INDIC_ONNX_REPO_RAW}/onnx_inference.py"),
    ("config.json", f"{_INDIC_ONNX_REPO_RAW}/onnx_model/config.json"),
    ("tokenizer.json", f"{_INDIC_ONNX_REPO_RAW}/onnx_model/tokenizer.json"),
    ("encoder.onnx", f"{_INDIC_ONNX_REPO_RESOLVE}/onnx_model/encoder.onnx"),
    ("decoder.onnx", f"{_INDIC_ONNX_REPO_RESOLVE}/onnx_model/decoder.onnx"),
)

_TOKEN_PATTERN = re.compile(r"[^\s.,!?;:\"'()\-।]+")
_cached_onnx: Any = None
_cached_onnx_dir: Path | None = None


def indic_onnx_cache_dir() -> Path:
    return repo_root() / ".cache" / "indic_transliterate"


def is_indic_onnx_installed(cache_dir: Path | None = None) -> bool:
    target = cache_dir if cache_dir is not None else indic_onnx_cache_dir()
    return all((target / name).is_file() for name, _url in INDIC_ONNX_FILES)


def download_indic_onnx_model(cache_dir: Path | None = None) -> Path:
    target = cache_dir if cache_dir is not None else indic_onnx_cache_dir()
    target.mkdir(parents=True, exist_ok=True)
    for name, url in INDIC_ONNX_FILES:
        destination = target / name
        if destination.is_file() and destination.stat().st_size > 0:
            continue
        partial_path = target / f"{name}.part"
        urllib.request.urlretrieve(url, partial_path)
        partial_path.replace(destination)
    return target


def unload_indic_onnx() -> None:
    global _cached_onnx, _cached_onnx_dir
    _cached_onnx = None
    _cached_onnx_dir = None


def _load_indic_onnx(cache_dir: Path) -> Any:
    global _cached_onnx, _cached_onnx_dir
    if _cached_onnx is not None and _cached_onnx_dir == cache_dir:
        return _cached_onnx
    module_path = cache_dir / "onnx_inference.py"
    spec = importlib.util.spec_from_file_location("bakbak_indic_onnx", module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {module_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    instance = module.OnnxTransliterator(cache_dir)
    _cached_onnx = instance
    _cached_onnx_dir = cache_dir
    return instance


def transliterate_indic_onnx(
    text: str,
    language: str,
    *,
    cache_dir: Path | None = None,
    beam_size: int = 2,
) -> str:
    normalized = language.strip().lower()
    if not text or text.isascii() or normalized not in INDIC_ONNX_SUPPORTED_LANGUAGES:
        return text
    target = cache_dir if cache_dir is not None else indic_onnx_cache_dir()
    if not is_indic_onnx_installed(target):
        LOGGER.warning("Indic-Transliterate ONNX model not found in %s", target)
        return text
    model = _load_indic_onnx(target)
    direction = f"{normalized}-en"

    def _replace(match: re.Match[str]) -> str:
        word = match.group(0)
        if word.isascii():
            return word
        return str(model.translate(word, direction, beam_size=beam_size))

    return _TOKEN_PATTERN.sub(_replace, text).replace("।", ".")


def transliterate_text(
    text: str,
    language: str,
    *,
    engine: str | None = None,
) -> str:
    if not text or text.isascii() or language.strip().lower() == "en":
        return text
    chosen = engine if engine is not None else settings.transliteration_engine
    try:
        if chosen == "indic_onnx":
            return transliterate_indic_onnx(
                text,
                language,
                beam_size=settings.indic_onnx_beam_size,
            )
    except Exception:
        LOGGER.exception("Transliteration failed for engine=%s", chosen)
        return text
    return text
