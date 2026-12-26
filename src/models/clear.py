import math
import os
import sys
import tempfile

import numpy as np
import onnxruntime as ort
import soundfile as sf
from faster_whisper import decode_audio
from huggingface_hub import hf_hub_download
from libdf import DF, erb, erb_norm, unit_norm
from scipy.signal import resample_poly

from constants.config import CLEAR_REPO
from constants.settings import settings
from models.catalog import (
    ModelNotInstalledError,
    get_model_specs,
    resolve_model_file,
)

MODEL_RATE = 48_000
OUT_RATE = 16_000

FFT, HOP, NB_ERB, NB_DF = 960, 480, 32, 96
NORM_ALPHA = 0.99

# The ONNX model takes 200 frames per call; keep only the middle of overlapping
# windows to discard RNN warm-up and edge effects.
WIN = 200
MARGIN = 40
STEP = WIN - 2 * MARGIN


def model_path() -> str:
    from models.download.storage import resolve_model_dir as resolve_registry_dir
    from models.registry import load_registry, resolve_registry_entry

    entry = resolve_registry_entry(
        load_registry(),
        "clear",
        clear_file=settings.clear_file,
    )
    if entry is not None:
        managed_dir = resolve_registry_dir(settings.models_dir, entry)
        if managed_dir is not None:
            candidate = managed_dir / settings.clear_file
            if candidate.is_file():
                return str(candidate)
    spec = get_model_specs(clear_file=settings.clear_file)["clear"]
    resolved = resolve_model_file(settings.models_dir, spec, settings.clear_file)
    if resolved is not None:
        return str(resolved)
    try:
        return hf_hub_download(CLEAR_REPO, settings.clear_file, local_files_only=True)
    except OSError as exc:
        raise ModelNotInstalledError("Model not installed. Open settings.") from exc


def _as_real(x: np.ndarray) -> np.ndarray:
    return np.stack([np.real(x), np.imag(x)], axis=-1).astype(np.float32)


class ClearEnhancer:
    def __init__(self, threads: int = 4):
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = min(threads, os.cpu_count() or threads)
        self._session: ort.InferenceSession | None = ort.InferenceSession(
            model_path(), opts, providers=["CPUExecutionProvider"]
        )
        self._df: DF | None = DF(
            sr=MODEL_RATE,
            fft_size=FFT,
            hop_size=HOP,
            nb_bands=NB_ERB,
            min_nb_erb_freqs=2,
        )

    def unload(self) -> None:
        self._session = None
        self._df = None

    def describe(self) -> str:
        assert self._session is not None
        ins = [(i.name, i.shape, i.type) for i in self._session.get_inputs()]
        outs = [(o.name, o.shape, o.type) for o in self._session.get_outputs()]
        return f"inputs={ins} outputs={outs}"

    def clean(self, path: str) -> str:
        """Return the path of a denoised 16 kHz mono wav (caller deletes it)."""
        audio = decode_audio(path, sampling_rate=MODEL_RATE, split_stereo=False)
        assert isinstance(audio, np.ndarray)
        if audio.size == 0:
            raise ValueError(f"no audio in {path}")

        enhanced = self.clean_array(audio, MODEL_RATE)

        fd, out = tempfile.mkstemp(suffix=".wav", prefix="clear_")
        os.close(fd)
        sf.write(out, enhanced, OUT_RATE, subtype="PCM_16")
        return out

    def clean_array(
        self, audio: np.ndarray, sample_rate: int = MODEL_RATE
    ) -> np.ndarray:
        """Denoise mono audio and return a 16 kHz float32 array."""
        if audio.size == 0:
            return np.empty(0, dtype=np.float32)

        samples = audio.astype(np.float32, copy=False)
        if sample_rate != MODEL_RATE:
            divisor = math.gcd(MODEL_RATE, sample_rate)
            samples = resample_poly(
                samples, MODEL_RATE // divisor, sample_rate // divisor
            ).astype(np.float32)

        enhanced = self._enhance(samples)
        enhanced = resample_poly(enhanced, OUT_RATE, MODEL_RATE)
        return np.clip(enhanced, -1.0, 1.0).astype(np.float32)

    def _enhance(self, audio: np.ndarray) -> np.ndarray:
        assert self._df is not None and self._session is not None
        n = audio.size
        x = np.pad(audio, (0, FFT)).reshape(1, -1)

        spec = self._df.analysis(x)
        feat_erb = erb_norm(erb(spec, self._df.erb_widths()), NORM_ALPHA)
        feat_spec = unit_norm(spec[..., :NB_DF], NORM_ALPHA)
        frames = spec.shape[1]

        spec_r = _as_real(spec[0])
        erb_r = np.asarray(feat_erb[0], dtype=np.float32)
        fspec_r = _as_real(feat_spec[0])

        windows = math.ceil(frames / STEP)
        total = MARGIN + windows * STEP + MARGIN
        pad_after = total - MARGIN - frames

        def _pad(a: np.ndarray) -> np.ndarray:
            return np.pad(a, [(MARGIN, pad_after)] + [(0, 0)] * (a.ndim - 1))

        spec_p, erb_p, fspec_p = _pad(spec_r), _pad(erb_r), _pad(fspec_r)

        out = np.zeros_like(spec_r)
        for start in range(0, frames, STEP):
            sl = slice(start, start + WIN)
            raw = self._session.run(
                None,
                {
                    "spec": spec_p[sl][None, None],
                    "feat_erb": erb_p[sl][None, None],
                    "feat_spec": fspec_p[sl][None, None],
                },
            )[0]
            assert isinstance(raw, np.ndarray)
            res = raw[0, 0]
            keep = res[MARGIN : MARGIN + STEP][: frames - start]
            out[start : start + len(keep)] = keep

        enh = (out[..., 0] + 1j * out[..., 1]).astype(np.complex64)[None]
        wav = self._df.synthesis(np.ascontiguousarray(enh))[0]
        delay = FFT - HOP
        wav = wav[delay : delay + n]
        if wav.size < n:
            wav = np.pad(wav, (0, n - wav.size))
        return wav.astype(np.float32)


if __name__ == "__main__":
    enhancer = ClearEnhancer()
    if len(sys.argv) == 1:
        print(enhancer.describe())
    elif len(sys.argv) == 2:
        print(enhancer.clean(sys.argv[1]))
    else:
        sys.exit("usage: python clear.py [audio_file]")
