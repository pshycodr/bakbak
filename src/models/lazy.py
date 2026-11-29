import ctypes
import gc
import time


def _release_memory() -> None:
    gc.collect()
    try:
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except (OSError, AttributeError):
        pass


class OnDemand:
    def __init__(self, name: str, load, keep: bool = False) -> None:
        self._name = name
        self._load = load
        self._keep = keep
        self._obj = None
        self._pinned = False

    def acquire(self):
        if self._obj is None:
            start = time.perf_counter()
            self._obj = self._load()
            print(f"{self._name} loaded in {time.perf_counter() - start:.2f}s")
        self._pinned = True
        return self._obj

    def release(self) -> None:
        self._pinned = False
        if not self._keep and self._obj is not None:
            if hasattr(self._obj, "unload"):
                self._obj.unload()
            self._obj = None
            _release_memory()

    def detect(self, path):
        return self._call("detect", path)

    def detect_array(self, audio, sample_rate):
        return self._call("detect_array", audio, sample_rate)

    def clean(self, path):
        return self._call("clean", path)

    def clean_array(self, audio, sample_rate):
        return self._call("clean_array", audio, sample_rate)

    def transcribe(self, path, language):
        return self._call("transcribe", path, language)

    def transcribe_array(self, audio_16k, language):
        return self._call("transcribe_array", audio_16k, language)

    def format(self, text):
        return self._call("format", text)

    def _call(self, method: str, *args):
        was_pinned = self._pinned
        try:
            if self._obj is None:
                start = time.perf_counter()
                self._obj = self._load()
                print(f"{self._name} loaded in {time.perf_counter() - start:.2f}s")
            return getattr(self._obj, method)(*args)
        finally:
            if not self._keep and not was_pinned and self._obj is not None:
                if hasattr(self._obj, "unload"):
                    self._obj.unload()
                self._obj = None
                _release_memory()
