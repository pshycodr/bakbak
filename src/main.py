import sys

from constants.version import get_version
from core.pipeline import build_pipeline


def main() -> None:
    if sys.argv[1:] == ["--version"]:
        print(f"bakbak {get_version()}")
        sys.exit(0)
    if sys.argv[1:] == ["--self-test"]:
        from system.self_test import run_self_test

        sys.exit(run_self_test())
    if len(sys.argv) == 1:
        from app import run_live

        sys.exit(run_live(open_settings=False))
    if sys.argv[1:] == ["--settings"]:
        from app import run_live

        sys.exit(run_live(open_settings=True))
    if len(sys.argv) in (2, 3) and not sys.argv[1].startswith("-"):
        result = build_pipeline().run(*sys.argv[1:])
        print(result.language, result.text, sep="\n")
    else:
        sys.exit(
            "usage: bakbak [--settings | --version | --self-test] | "
            "python main.py audio_file [language]"
        )


if __name__ == "__main__":
    main()
