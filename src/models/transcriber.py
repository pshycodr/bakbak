from collections.abc import Callable
from typing import Any


class Transcriber:
    def __init__(
        self,
        engines: dict[str, Any],
        fallback: Any,
        *,
        role_engine_fn: Callable[[str], Any] | None = None,
        all_handles_fn: Callable[[], list[Any]] | None = None,
    ) -> None:
        self._engines = engines
        self._fallback = fallback
        self._role_engine_fn = role_engine_fn
        self._all_handles_fn = all_handles_fn

    def engine_for(self, language: str) -> Any:
        if self._role_engine_fn is not None:
            return self._role_engine_fn(language)
        return self._engines.get(language, self._fallback)

    def all_handles(self) -> list[Any]:
        if self._all_handles_fn is not None:
            return self._all_handles_fn()
        seen: list[Any] = []
        for handle in [*self._engines.values(), self._fallback]:
            if handle is not None and handle not in seen:
                seen.append(handle)
        return seen

    def transcribe(self, path: str, language: str) -> str:
        return str(self.engine_for(language).transcribe(path, language))

    def transcribe_array(self, audio_16k: Any, language: str) -> str:
        return str(self.engine_for(language).transcribe_array(audio_16k, language))
