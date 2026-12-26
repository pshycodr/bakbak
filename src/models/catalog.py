import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from constants.config import (
    CLEAR_REPO,
    INDIC_ONNX_REPO,
    INDIC_ONNX_REV,
    WISPER_MODEL_DETECTION,
)

_WHISPER_SIZES = {
    "base.en": 145 * 1024 * 1024,
    "small.en": 484 * 1024 * 1024,
    "medium.en": 1528 * 1024 * 1024,
}


class ModelNotInstalledError(RuntimeError):
    """Raised when a required model is missing from the configured model folder."""


@dataclass(frozen=True)
class ModelFile:
    rel_path: str
    url: str
    size: int = 0
    sha256: str | None = None


@dataclass(frozen=True)
class ModelSpec:
    model_id: str
    title: str
    subtitle: str
    repo: str
    revision: str
    approx_bytes: int
    files: tuple[ModelFile, ...]
    licence_name: str
    licence_url: str
    is_engine: bool = False


def _hf_url(repo: str, revision: str, filename: str) -> str:
    return f"https://huggingface.co/{repo}/resolve/{revision}/{filename}"


def _whisper_files(repo: str) -> tuple[ModelFile, ...]:
    return tuple(
        ModelFile(rel_path=name, url=_hf_url(repo, "main", name))
        for name in ("config.json", "model.bin", "tokenizer.json", "vocabulary.txt")
    )


def get_model_specs(
    whisper_model: str = "small.en",
    clear_file: str = "clear-studio.onnx",
) -> dict[str, ModelSpec]:
    whisper_repo = f"Systran/faster-whisper-{whisper_model}"
    detector_repo = f"Systran/faster-whisper-{WISPER_MODEL_DETECTION}"
    hima_files = (
        "embed.npy",
        "keep_ids.json",
        "mel_filters.npy",
        "start_of_text.npy",
        "tokenizer_config.json",
        "tokenizer.json",
        "onnx/encoder_model_int8.onnx",
        "onnx/encoder_model_int8.onnx_data",
        "onnx/decoder_model_int8.onnx",
        "onnx/decoder_model_int8.onnx_data",
    )
    return {
        "whisper": ModelSpec(
            model_id="whisper",
            title=f"Whisper ({whisper_model})",
            subtitle="Fast, accurate English speech recognition.",
            repo=whisper_repo,
            revision="main",
            approx_bytes=_WHISPER_SIZES.get(whisper_model, 484 * 1024 * 1024),
            files=_whisper_files(whisper_repo),
            licence_name="MIT Licence (faster-whisper / Whisper)",
            licence_url="https://github.com/SYSTRAN/faster-whisper/blob/master/LICENSE",
            is_engine=True,
        ),
        "hima": ModelSpec(
            model_id="hima",
            title="Hima ASR (ONNX int8)",
            subtitle="Indian languages (Hindi, Bengali, and more) and English.",
            repo=INDIC_ONNX_REPO,
            revision=INDIC_ONNX_REV,
            approx_bytes=576 * 1024 * 1024,
            files=tuple(
                ModelFile(
                    rel_path=name, url=_hf_url(INDIC_ONNX_REPO, INDIC_ONNX_REV, name)
                )
                for name in hima_files
            ),
            licence_name="Apache-2.0 / Gemma Terms",
            licence_url="https://github.com/Prahaladha-Reddy/hima?tab=Apache-2.0-1-ov-file",
            is_engine=True,
        ),
        "detector": ModelSpec(
            model_id="detector",
            title=f"Language detector ({WISPER_MODEL_DETECTION})",
            subtitle="Detects spoken language when both engines are enabled.",
            repo=detector_repo,
            revision="main",
            approx_bytes=145 * 1024 * 1024,
            files=_whisper_files(detector_repo),
            licence_name="MIT Licence (faster-whisper)",
            licence_url="https://github.com/SYSTRAN/faster-whisper/blob/master/LICENSE",
        ),
        "clear": ModelSpec(
            model_id="clear",
            title=f"Noise cleanup ({clear_file})",
            subtitle="Removes background noise before transcription.",
            repo=CLEAR_REPO,
            revision="main",
            approx_bytes=15 * 1024 * 1024,
            files=(
                ModelFile(
                    rel_path=clear_file, url=_hf_url(CLEAR_REPO, "main", clear_file)
                ),
            ),
            licence_name="Apache-2.0 Licence",
            licence_url="https://huggingface.co/desert-ant-labs/clear",
        ),
        "s1-mini": ModelSpec(
            model_id="s1-mini",
            title="S1-mini formatter (Q4_K_M)",
            subtitle="Cleans punctuation, casing, and structure for Whisper output.",
            repo="superwhisper/s1-mini-GGUF",
            revision="main",
            approx_bytes=400 * 1024 * 1024,
            files=(
                ModelFile(
                    rel_path="s1-mini-q4_k_m.gguf",
                    url=_hf_url(
                        "superwhisper/s1-mini-GGUF", "main", "s1-mini-q4_k_m.gguf"
                    ),
                ),
            ),
            licence_name="Apache-2.0 Licence",
            licence_url="https://huggingface.co/superwhisper/s1-mini-GGUF",
        ),
    }


def repo_slug(repo: str) -> str:
    return repo.replace("/", "--")


def local_model_dir(models_dir: Path, spec: ModelSpec) -> Path:
    return models_dir / "local" / repo_slug(spec.repo)


def managed_model_dir(models_dir: Path, spec: ModelSpec) -> Path:
    return models_dir / f"{spec.model_id}@{spec.revision}"


def _hub_snapshots(models_dir: Path, spec: ModelSpec) -> list[Path]:
    snap_root = models_dir / "hub" / f"models--{repo_slug(spec.repo)}" / "snapshots"
    if not snap_root.is_dir():
        return []
    return [p for p in snap_root.iterdir() if p.is_dir()]


def _has_all_files(root: Path, files: tuple[ModelFile, ...]) -> bool:
    for item in files:
        target = root / item.rel_path
        if not target.is_file() or target.stat().st_size == 0:
            return False
    return True


def resolve_model_dir(models_dir: Path, spec: ModelSpec) -> Path | None:
    managed_dir = managed_model_dir(models_dir, spec)
    if _has_all_files(managed_dir, spec.files):
        return managed_dir
    local_dir = local_model_dir(models_dir, spec)
    if _has_all_files(local_dir, spec.files):
        return local_dir
    for snap in _hub_snapshots(models_dir, spec):
        if _has_all_files(snap, spec.files):
            return snap
    return None


def resolve_model_file(models_dir: Path, spec: ModelSpec, rel_path: str) -> Path | None:
    managed_file = managed_model_dir(models_dir, spec) / rel_path
    if managed_file.is_file() and managed_file.stat().st_size > 0:
        return managed_file
    local_file = local_model_dir(models_dir, spec) / rel_path
    if local_file.is_file() and local_file.stat().st_size > 0:
        return local_file
    for snap in _hub_snapshots(models_dir, spec):
        candidate = snap / rel_path
        if candidate.is_file() and candidate.stat().st_size > 0:
            return candidate
    return None


def is_model_installed(models_dir: Path, spec: ModelSpec) -> bool:
    return resolve_model_dir(models_dir, spec) is not None


def any_model_installed(models_dir: Path, whisper_model: str, clear_file: str) -> bool:
    specs = get_model_specs(whisper_model=whisper_model, clear_file=clear_file)
    return any(is_model_installed(models_dir, spec) for spec in specs.values())


def missing_models(
    models_dir: Path,
    required_ids: tuple[str, ...],
    whisper_model: str,
    clear_file: str,
) -> list[ModelSpec]:
    specs = get_model_specs(whisper_model=whisper_model, clear_file=clear_file)
    return [
        specs[mid]
        for mid in required_ids
        if mid in specs and not is_model_installed(models_dir, specs[mid])
    ]


def missing_download_bytes(
    models_dir: Path,
    required_ids: tuple[str, ...],
    whisper_model: str,
    clear_file: str,
) -> int:
    return sum(
        spec.approx_bytes
        for spec in missing_models(models_dir, required_ids, whisper_model, clear_file)
    )


def format_bytes(num_bytes: int) -> str:
    if num_bytes <= 0:
        return "0 B"
    units = ("B", "KB", "MB", "GB", "TB")
    value = float(num_bytes)
    for unit in units:
        if value < 1024.0 or unit == units[-1]:
            if unit in ("B", "KB"):
                return f"{round(value)} {unit}"
            return f"{value:.1f} {unit}"
        value /= 1024.0
    return f"{num_bytes} B"


def validate_models_dir(
    path_str: str, required_bytes: int = 0
) -> tuple[bool, str, int]:
    """Validate that models_dir exists or can be created, is writable, and has enough free space."""
    if not path_str.strip():
        return False, "Choose a folder for storing models.", 0
    target = Path(path_str).expanduser()
    probe = target
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    if not probe.exists():
        return False, f"Parent folder does not exist: {probe}", 0
    if not os.access(probe, os.W_OK | os.X_OK):
        return False, f"No write permission for folder: {probe}", 0
    if target.exists() and not target.is_dir():
        return False, f"Path is not a folder: {target}", 0
    if target.exists() and not os.access(target, os.W_OK | os.X_OK):
        return False, f"Folder is not writable: {target}", 0
    try:
        free = shutil.disk_usage(probe).free
    except OSError as exc:
        return False, f"Cannot read disk space: {exc}", 0
    if required_bytes > 0 and free < required_bytes:
        return (
            False,
            f"Not enough free space ({format_bytes(free)} free, {format_bytes(required_bytes)} needed).",
            free,
        )
    return True, "", free


def remove_model_files(models_dir: Path, spec: ModelSpec) -> None:
    managed_dir = managed_model_dir(models_dir, spec)
    if managed_dir.exists():
        shutil.rmtree(managed_dir, ignore_errors=True)
    local_dir = local_model_dir(models_dir, spec)
    if local_dir.exists():
        shutil.rmtree(local_dir, ignore_errors=True)
    hub_dir = models_dir / "hub" / f"models--{repo_slug(spec.repo)}"
    if hub_dir.exists():
        shutil.rmtree(hub_dir, ignore_errors=True)


def move_models(src_dir: Path, dst_dir: Path) -> None:
    dst_dir.mkdir(parents=True, exist_ok=True)
    for sub in ("local", "hub"):
        src_sub = src_dir / sub
        if not src_sub.is_dir():
            continue
        dst_sub = dst_dir / sub
        dst_sub.mkdir(parents=True, exist_ok=True)
        for item in src_sub.iterdir():
            target = dst_sub / item.name
            if target.exists():
                continue
            shutil.move(str(item), str(target))
    for item in src_dir.iterdir():
        if not item.is_dir() or "@" not in item.name:
            continue
        target = dst_dir / item.name
        if target.exists():
            continue
        shutil.move(str(item), str(target))
