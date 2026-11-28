class Transcriber:
    def __init__(self, engines: dict, fallback) -> None:
        self._engines = engines
        self._fallback = fallback

    def engine_for(self, language: str):
        return self._engines.get(language, self._fallback)

    def transcribe(self, path: str, language: str) -> str:
        return self.engine_for(language).transcribe(path, language)

    def transcribe_array(self, audio_16k, language: str) -> str:
        return self.engine_for(language).transcribe_array(audio_16k, language)
