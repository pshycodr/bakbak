import ctypes
import gc
import sys
import time


def release_memory() -> None:
    gc.collect()
    if sys.platform.startswith("linux"):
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
        self._pin_count = 0
        self._stale = False

    @property
    def keep(self) -> bool:
        return self._keep

    @property
    def is_loaded(self) -> bool:
        return self._obj is not None

    def set_keep(self, keep: bool) -> None:
        """Toggle whether the loaded object stays in RAM after release.

        When turned off while no caller holds a pin, unloads immediately so RAM
        is reclaimed without waiting for the next run.
        """
        self._keep = keep
        if not keep and self._pin_count == 0 and self._obj is not None:
            self._unload_obj()
            self._stale = False

    def mark_stale(self) -> None:
        self._stale = True
        if self._pin_count == 0 and self._obj is not None:
            self._unload_obj()
            self._stale = False

    def _load_obj(self):
        start = time.perf_counter()
        obj = self._load()
        print(f"{self._name} loaded in {time.perf_counter() - start:.2f}s")
        return obj

    def _unload_obj(self) -> None:
        if self._obj is not None:
            if hasattr(self._obj, "unload"):
                self._obj.unload()
            self._obj = None
            release_memory()

    def acquire(self):
        if self._stale and self._pin_count == 0:
            self._unload_obj()
            self._stale = False
        if self._obj is None:
            self._obj = self._load_obj()
        self._pin_count += 1
        return self._obj

    def release(self) -> None:
        if self._pin_count > 0:
            self._pin_count -= 1
        if (
            self._pin_count == 0
            and (not self._keep or self._stale)
            and self._obj is not None
        ):
            self._unload_obj()
            self._stale = False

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
        obj = self.acquire()
        try:
            return getattr(obj, method)(*args)
        finally:
            self.release()
