import json
import logging
import subprocess
import sys
from collections import Counter
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(message)s")
LOGGER = logging.getLogger(__name__)


def _collect_errors(root: Path) -> tuple[Counter[str], list[dict[str, object]]]:
    proc = subprocess.run(
        ["uv", "run", "basedpyright", "--outputjson", "src/", "test/"],
        capture_output=True,
        text=True,
        check=False,
    )
    if not proc.stdout.strip():
        LOGGER.error("basedpyright failed: %s", proc.stderr)
        sys.exit(2)
    data = json.loads(proc.stdout)
    counts: Counter[str] = Counter()
    errors: list[dict[str, object]] = []
    for diag in data.get("generalDiagnostics", []):
        if diag.get("severity") != "error":
            continue
        rel = Path(diag["file"]).resolve().relative_to(root).as_posix()
        counts[rel] += 1
        errors.append({"file": rel, "diag": diag})
    return counts, errors


def main() -> int:
    root = Path.cwd().resolve()
    baseline_path = root / "scripts" / "basedpyright_baseline.json"
    baseline: dict[str, int] = json.loads(baseline_path.read_text(encoding="utf-8"))
    counts, errors = _collect_errors(root)

    regressions = {
        path: count for path, count in counts.items() if count > baseline.get(path, 0)
    }
    if not regressions:
        LOGGER.info(
            "basedpyright ok: %d errors (baseline max %d)",
            sum(counts.values()),
            sum(baseline.values()),
        )
        return 0

    for item in errors:
        rel = str(item["file"])
        if rel not in regressions:
            continue
        diag = item["diag"]
        assert isinstance(diag, dict)
        rng = diag.get("range", {})
        line = rng.get("start", {}).get("line", 0) + 1 if isinstance(rng, dict) else 0
        LOGGER.error("%s:%d: %s", rel, line, diag.get("message", ""))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
