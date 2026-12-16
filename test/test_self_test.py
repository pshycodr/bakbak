import importlib
import unittest
from pathlib import Path
from unittest.mock import patch

from system import self_test
from system.self_test import APP_MODULES, run_self_test

_SRC = Path(__file__).resolve().parents[1] / "src"


def _discover_source_modules() -> set[str]:
    modules: set[str] = set()
    for path in sorted(_SRC.rglob("*.py")):
        parts = list(path.relative_to(_SRC).parts)
        if parts[-1] == "__init__.py":
            parts = parts[:-1]
        else:
            parts[-1] = parts[-1].removesuffix(".py")
        if parts:
            modules.add(".".join(parts))
    return modules


class SelfTestCoverageTests(unittest.TestCase):
    def test_every_source_module_is_listed(self) -> None:
        discovered = _discover_source_modules()
        missing = sorted(discovered - set(APP_MODULES))
        self.assertEqual(
            missing,
            [],
            f"Modules under src/ missing from system.self_test.APP_MODULES: {missing}",
        )

    def test_every_listed_module_exists(self) -> None:
        discovered = _discover_source_modules()
        stray = sorted(set(APP_MODULES) - discovered)
        self.assertEqual(
            stray,
            [],
            f"Modules in system.self_test.APP_MODULES not found under src/: {stray}",
        )

    def test_list_is_explicit_without_duplicates(self) -> None:
        self.assertIsInstance(APP_MODULES, tuple)
        self.assertEqual(len(APP_MODULES), len(set(APP_MODULES)))

    def test_self_test_imports_every_listed_module(self) -> None:
        imported: list[str] = []
        real_import = importlib.import_module

        def record(name: str, package: str | None = None):
            imported.append(name)
            return real_import(name, package)

        with (
            patch.object(self_test.importlib, "import_module", side_effect=record),
            patch.dict("os.environ", {"QT_QPA_PLATFORM": "offscreen"}, clear=False),
        ):
            self.assertEqual(run_self_test(), 0)

        missing = [mod for mod in APP_MODULES if mod not in imported]
        self.assertEqual(missing, [], f"self-test did not import: {missing}")


if __name__ == "__main__":
    unittest.main()
