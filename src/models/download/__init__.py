from models.download.compat import DownloadManager
from models.download.manager import AsyncDownloadManager
from models.download.storage import (
    check_disk_space,
    detect_hf_cache,
    is_entry_installed,
    model_install_dir,
    remove_model_files,
    resolve_model_dir,
)
from models.download.verifier import SlicedHashVerifier

STATE_NOT_INSTALLED = "not_installed"
STATE_QUEUED = "queued"
STATE_DOWNLOADING = "downloading"
STATE_VERIFYING = "verifying"
STATE_INSTALLED = "installed"
STATE_FAILED = "failed"

__all__ = [
    "STATE_DOWNLOADING",
    "STATE_FAILED",
    "STATE_INSTALLED",
    "STATE_NOT_INSTALLED",
    "STATE_QUEUED",
    "STATE_VERIFYING",
    "AsyncDownloadManager",
    "DownloadManager",
    "SlicedHashVerifier",
    "check_disk_space",
    "detect_hf_cache",
    "is_entry_installed",
    "model_install_dir",
    "remove_model_files",
    "resolve_model_dir",
]
