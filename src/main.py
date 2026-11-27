import sys

from pipeline import build_pipeline

if len(sys.argv) not in (2, 3):
    sys.exit("usage: python pipeline.py audio_file [language]")
result = build_pipeline().run(*sys.argv[1:])
print(result.language, result.text, sep="\n")
