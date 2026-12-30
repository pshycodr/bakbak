import ast
import unittest
from pathlib import Path

_ALLOW_LIST = {
    "src/audio/recorder.py",
    "src/core/live_session.py",
    "src/system/hotkey.py",
    "src/system/hotkey_win32.py",
}

_BANNED_NAMES = {"QThread", "threading", "multiprocessing"}


def _uses_banned_concurrency(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    hits: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] in _BANNED_NAMES:
                    hits.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            mod = (node.module or "").split(".")[0]
            if mod in _BANNED_NAMES:
                hits.append(node.module or "")
            for alias in node.names:
                if alias.name in _BANNED_NAMES:
                    hits.append(alias.name)
    return hits


class NoNewConcurrencyTests(unittest.TestCase):
    def test_no_qthread_threading_or_multiprocessing_outside_allow_list(self) -> None:
        root = Path(__file__).resolve().parent.parent
        offenders: dict[str, list[str]] = {}
        for py_file in sorted((root / "src").rglob("*.py")):
            rel = py_file.relative_to(root).as_posix()
            if rel in _ALLOW_LIST:
                continue
            hits = _uses_banned_concurrency(py_file)
            if hits:
                offenders[rel] = hits
        self.assertEqual(offenders, {})
