import argparse
import logging
import sys
from pathlib import Path

from huggingface_hub import snapshot_download

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from models.backends import BackendRunner, HimaBackend, SherpaBackend, WhisperBackend
from models.registry import get_entry, load_registry

logging.basicConfig(level=logging.INFO, format="%(message)s")
LOGGER = logging.getLogger(__name__)


def _rss_mb() -> float:
    for line in Path("/proc/self/status").read_text(encoding="utf-8").splitlines():
        if line.startswith("VmRSS:"):
            return int(line.split()[1]) / 1024.0
    return 0.0


def measure_model(model_id: str, model_dir: Path | None = None) -> float:
    entries = load_registry()
    entry = get_entry(entries, model_id)
    if entry is None:
        raise SystemExit(f"Unknown model id: {model_id}")

    resolved = model_dir or Path(
        snapshot_download(
            entry.source.repo,
            revision=entry.source.revision,
            local_files_only=True,
        )
    )
    if entry.backend == "whisper":
        runner = BackendRunner(WhisperBackend(entry), entry, pad_min_seconds=0.0)
    elif entry.backend == "hima":
        runner = BackendRunner(HimaBackend(entry), entry, pad_min_seconds=1.0)
    elif entry.backend == "sherpa":
        runner = BackendRunner(SherpaBackend(entry), entry, pad_min_seconds=0.5)
    else:
        raise SystemExit(f"Unsupported backend for measurement: {entry.backend}")

    base = _rss_mb()
    runner.load(resolved, settings=None)
    loaded = _rss_mb()
    delta = loaded - base
    runner.release()
    after = _rss_mb()
    LOGGER.info(
        "%s: base=%.1f MB loaded=%.1f MB delta=%.1f MB after_release=%.1f MB",
        model_id,
        base,
        loaded,
        delta,
        after,
    )
    return delta


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("model_id")
    parser.add_argument("--model-dir", type=Path, default=None)
    args = parser.parse_args()
    measure_model(args.model_id, args.model_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
