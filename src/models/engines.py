class WhisperEngine:
    def __init__(self, model):
        self._model = model

    def transcribe(self, path: str, language: str) -> str:
        segments, _ = self._model.transcribe(path, language=language)
        return " ".join(s.text.strip() for s in segments)


class HimaEngine:
    def __init__(self, model, style: str = "mixed"):
        self._model = model
        self._style = style

    def transcribe(self, path: str, language: str) -> str:
        result = self._model.transcribe(path, language=language, style=self._style)
        return str(result).strip()
