import os
import sys
from pathlib import Path

from PySide6.QtCore import QStandardPaths


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False) or "__compiled__" in globals())


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def resource_path(*parts: str) -> Path:
    if is_frozen():
        exe_dir = Path(sys.executable).resolve().parent
        candidate = exe_dir.joinpath(*parts)
        if candidate.exists():
            return candidate
    for base in (repo_root(), Path(__file__).resolve().parents[1]):
        candidate = base.joinpath(*parts)
        if candidate.exists():
            return candidate
    return repo_root().joinpath(*parts)


def assets_dir() -> Path:
    return resource_path("assets")


def registry_path() -> Path:
    local = Path(__file__).resolve().parents[1] / "models" / "registry.json"
    if local.exists():
        return local
    bundled = resource_path("models", "registry.json")
    if bundled.exists():
        return bundled
    return resource_path("src", "models", "registry.json")


def user_config_dir() -> Path:
    raw = QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.AppConfigLocation
    )
    base = Path(raw) if raw else Path.home() / ".config"
    if base.name != "bakbak":
        base = base / "bakbak"
    return base


def user_models_dir() -> Path:
    env_home = os.environ.get("HF_HOME", "").strip()
    if env_home:
        return Path(env_home).expanduser().resolve()
    if sys.platform.startswith("linux"):
        return (Path.home() / ".cache" / "huggingface").resolve()
    raw = QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.AppDataLocation
    )
    if raw:
        base = Path(raw)
        if base.name != "bakbak":
            base = base / "bakbak"
        return (base / "models").resolve()
    return (Path.home() / ".cache" / "huggingface").resolve()


def user_cache_dir() -> Path:
    raw = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.CacheLocation)
    base = Path(raw) if raw else Path.home() / ".cache"
    if base.name != "bakbak":
        base = base / "bakbak"
    return base


def cache_search_roots(models_dir: Path) -> list[Path]:
    home_hf = Path.home() / ".cache" / "huggingface"
    if is_frozen():
        return [models_dir, home_hf]
    return [models_dir, Path(".cache/huggingface"), home_hf]
