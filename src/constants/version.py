import tomllib
from importlib.metadata import PackageNotFoundError, version

from system.paths import resource_path


def get_version() -> str:
    pyproject = resource_path("pyproject.toml")
    if pyproject.is_file():
        data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
        project = data.get("project")
        if isinstance(project, dict) and isinstance(project.get("version"), str):
            return project["version"]
    bundled = resource_path("constants", "VERSION")
    if bundled.is_file():
        text = bundled.read_text(encoding="utf-8").strip()
        if text:
            return text
    try:
        return version("bakbak")
    except PackageNotFoundError as exc:
        raise RuntimeError("Cannot determine BakBak version") from exc
