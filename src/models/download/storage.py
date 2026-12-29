import hashlib
import shutil
from pathlib import Path
from typing import Protocol

from PySide6.QtCore import QStorageInfo

from schemas.models import RegistryEntry, RegistryFile
from system.paths import cache_search_roots


class StorageInfoLike(Protocol):
    def bytesAvailable(self) -> int: ...

    def isValid(self) -> bool: ...


def existing_parent(path: Path) -> Path:
    cur = path.expanduser().resolve()
    while not cur.exists() and cur != cur.parent:
        cur = cur.parent
    return cur


def model_install_dir(models_dir: Path, entry: RegistryEntry) -> Path:
    return models_dir.expanduser() / f"{entry.id}@{entry.source.revision}"


def _file_matches_sha256(path: Path, expected_sha256: str) -> bool:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().lower() == expected_sha256.lower().strip()


def is_valid_model_file(path: Path, model_file: RegistryFile) -> bool:
    if not path.is_file():
        return False
    actual_size = path.stat().st_size
    if actual_size == 0:
        return False
    if model_file.size > 0:
        return actual_size == model_file.size
    if model_file.sha256.strip():
        return _file_matches_sha256(path, model_file.sha256)
    return True


def _has_all_files(root: Path, entry: RegistryEntry) -> bool:
    if not root.is_dir() or not entry.files:
        return False
    return all(is_valid_model_file(root / mf.path, mf) for mf in entry.files)


def is_entry_installed(models_dir: Path, entry: RegistryEntry) -> bool:
    return _has_all_files(model_install_dir(models_dir, entry), entry)


def _cache_dirs_for_root(root: Path, entry: RegistryEntry) -> tuple[Path, Path, Path]:
    slug = entry.source.repo.replace("/", "--")
    base = root.expanduser()
    local_dir = base / "local" / slug
    snap_dir = base / "hub" / f"models--{slug}" / "snapshots" / entry.source.revision
    direct_snap = base / f"models--{slug}" / "snapshots" / entry.source.revision
    return local_dir, snap_dir, direct_snap


def detect_hf_cache(entry: RegistryEntry, roots: list[Path]) -> Path | None:
    for root in roots:
        for candidate in _cache_dirs_for_root(root, entry):
            if _has_all_files(candidate, entry):
                return candidate
    return None


def resolve_model_dir(models_dir: Path, entry: RegistryEntry) -> Path | None:
    managed = model_install_dir(models_dir, entry)
    if _has_all_files(managed, entry):
        return managed
    return detect_hf_cache(entry, cache_search_roots(models_dir))


def check_disk_space(
    models_dir: Path,
    required_bytes: int,
    storage_info: StorageInfoLike | None = None,
) -> tuple[bool, str | None]:
    if required_bytes <= 0:
        return True, None
    target = existing_parent(models_dir)
    info = storage_info if storage_info is not None else QStorageInfo(str(target))
    if not info.isValid():
        return True, None
    avail = int(info.bytesAvailable())
    if avail < required_bytes:
        need_mb = required_bytes / (1024 * 1024)
        have_mb = avail / (1024 * 1024)
        return (
            False,
            f"Not enough disk space: need {need_mb:.0f} MB, have {have_mb:.0f} MB",
        )
    return True, None


def remove_model_files(
    models_dir: Path, entry: RegistryEntry, protected_ids: set[str]
) -> None:
    if entry.id in protected_ids:
        raise ValueError(f"{entry.name} is currently in use and cannot be removed")
    candidates = (
        model_install_dir(models_dir, entry),
        *_cache_dirs_for_root(models_dir, entry),
    )
    for target in candidates:
        if target.exists():
            shutil.rmtree(target)
