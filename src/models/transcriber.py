class Transcriber:
    def __init__(self, engines: dict, fallback):
        self._engines = engines
        self._fallback = (
            fallback  # used for every other language ("Prahaladha/hima-asr")
        )

    def transcribe(self, path: str, language: str) -> str:
        engine = self._engines.get(language, self._fallback)
        return engine.transcribe(path, language)
