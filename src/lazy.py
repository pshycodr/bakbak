import ctypes
import gc
import time


def _release_memory():
    gc.collect()
    try:
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except (OSError, AttributeError):
        pass


class OnDemand:
    def __init__(self, name: str, load, keep: bool = False):
        self._name = name
        self._load = load
        self._keep = keep
        self._obj = None

    def detect(self, path):
        return self._call("detect", path)

    def transcribe(self, path, language):
        return self._call("transcribe", path, language)

    def format(self, text):
        return self._call("format", text)

    def _call(self, method, *args):
        try:
            if self._obj is None:
                start = time.perf_counter()
                self._obj = self._load()
                print(f"{self._name} loaded in {time.perf_counter() - start}s")

            return getattr(self._obj, method)(*args)
        finally:
            if not self._keep:
                self._obj = None  # drop the only reference
                _release_memory()

    def clean(self, path):
        return self._call("clean", path)
