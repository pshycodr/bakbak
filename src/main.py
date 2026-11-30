import sys

from core.pipeline import build_pipeline


def main() -> None:
    if len(sys.argv) == 1:
        from app import run_live

        sys.exit(run_live())
    if len(sys.argv) in (2, 3):
        result = build_pipeline().run(*sys.argv[1:])
        print(result.language, result.text, sep="\n")
    else:
        sys.exit("usage: python main.py [audio_file [language]]")


if __name__ == "__main__":
    main()
