"""Hima-ASR with ONNX Runtime (CPU only, no torch).

Source: Prahaladha/hima-asr-ONNX (revision 18fa854f8ecaf2f48fe7416035643f86da3834d8)
Copyright 2026 the Hima authors.
SPDX-License-Identifier: Apache-2.0
Licensed under the Apache License, Version 2.0 (see upstream LICENSE and NOTICE).

from hima_onnx import HimaONNX
m = HimaONNX("Prahaladha/hima-asr-ONNX", precision="q4")   # or a local folder; precision: "q4", "int8", "fp32"
print(m.transcribe("clip.wav", language="hi"))             # transcript
print(m.run("clip.wav", language="hi"))                    # transcript + every ready-made decision, one listen
print(m.decide("clip.wav", [{"q": "Is the caller asking for a refund?", "type": "yesno"}]))
"""

import json
import os
import re
import unicodedata

import numpy as np
import onnxruntime as ort

RATE, WINDOW, CHUNK = 16000, 50, 100
LANGUAGE_NAMES = {
    "as": "assamese",
    "bn": "bengali",
    "en": "english",
    "gu": "gujarati",
    "hi": "hindi",
    "kn": "kannada",
    "ml": "malayalam",
    "mr": "marathi",
    "or": "odia",
    "pa": "punjabi",
    "ta": "tamil",
    "te": "telugu",
}
_JOINERS = {"‌", "‍"}
_TAG = re.compile(r"<[^>]*>|\[[^\]]*\]")
_CHILLU_OF = {"ണ": "ൺ", "ന": "ൻ", "ര": "ർ", "ല": "ൽ", "ള": "ൾ", "ക": "ൿ"}
_CHILLU = re.compile("(?<!്)([ണനരലളക])്‍?(?![ഀ-ൿ])")


def clean_text(text):
    text = unicodedata.normalize("NFC", text or "")
    text = _CHILLU.sub(lambda m: _CHILLU_OF[m.group(1)], text)
    text = _TAG.sub(" ", text)
    out = []
    for i, ch in enumerate(text):
        kind = unicodedata.category(ch)[0]
        if ch in _JOINERS:
            out.append(ch)
        elif (
            ch in "'’"
            and 0 < i < len(text) - 1
            and text[i - 1].isalpha()
            and text[i + 1].isalpha()
        ):
            out.append("'")
        elif kind in "LMN":
            out.append(ch)
        else:
            out.append(" ")
    return " ".join("".join(out).lower().split())


def _loop_length(p):
    for size in range(1, 9):
        times = 6 if size == 1 else 4
        if len(p) >= size * times and p[-size * times :] == p[-size:] * times:
            return size
    for size in range(9, 81):
        if len(p) >= size * 3 and p[-size * 3 :] == p[-size:] * 3:
            return size
    return 0


def _cut_loop(p):
    size = _loop_length(p)
    if size == 0:
        return p
    unit = p[-size:]
    while len(p) >= 2 * size and p[-2 * size :] == unit * 2:
        p = p[:-size]
    return p


# ---- audio front end in numpy (same maths as Qwen3ASRFeatureExtractor, no torch) ----
def _log_mel(x, filters):
    """x: float32 mono 16 kHz. Returns (mel [128, T] padded to a multiple of 100, n_valid mel frames)."""
    if len(x) < 8000:
        x = np.pad(
            x, (0, 8000 - len(x))
        )  # short clips: zero-pad to 0.5 s (counted as real)
    n_fft, hop = 400, 160
    xp = np.pad(x, (n_fft // 2, n_fft // 2), mode="reflect")
    n_frames = 1 + (len(xp) - n_fft) // hop
    idx = np.arange(n_fft)[None, :] + hop * np.arange(n_frames)[:, None]
    win = (0.5 - 0.5 * np.cos(2 * np.pi * np.arange(n_fft) / n_fft)).astype(
        np.float32
    )  # periodic Hann
    spec = np.fft.rfft(xp[idx] * win, axis=1)
    mag = (spec.real**2 + spec.imag**2).astype(np.float32)[:-1].T  # [201, frames-1]
    log = np.log10(np.maximum(filters.T @ mag, 1e-10))
    log = np.maximum(log, log.max() - 8.0)
    log = ((log + 4.0) / 4.0).astype(np.float32)
    n_valid = log.shape[1]
    pad = (-n_valid) % CHUNK
    return np.pad(log, ((0, 0), (0, pad))), n_valid


def _post(n):
    for _ in range(3):
        n = (n - 1) // 2 + 1 if n > 0 else 0
    return n


def _find(path, name):
    """Look for a shared file in the variant folder, then its parents (repo layout: onnx/<variant>/, onnx/, repo root)."""
    d = os.path.abspath(path)
    for _ in range(3):
        if os.path.exists(os.path.join(d, name)):
            return d
        d = os.path.dirname(d)
    raise FileNotFoundError(f"{name} not found near {path}")


FILES = {
    "fp32": ("encoder_model.onnx", "decoder_model.onnx"),
    "int8": ("encoder_model_int8.onnx", "decoder_model_int8.onnx"),
    "q4": ("encoder_model_q4.onnx", "decoder_model_int8.onnx"),
}  # q4: 4-bit encoder, 8-bit writer


def _local(path, precision):
    del precision
    if os.path.isdir(path):
        return path
    raise FileNotFoundError(f"Local ONNX model directory not found: {path}")


class HimaONNX:
    def __init__(self, path=".", precision="q4", threads=None):
        from tokenizers import Tokenizer

        if precision not in FILES:
            raise ValueError(f"precision must be one of {list(FILES)}")
        path = _local(path, precision)
        self.root, self._head = path, None
        encoder, decoder = (os.path.join("onnx", f) for f in FILES[precision])
        so = ort.SessionOptions()
        so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        if threads:
            so.intra_op_num_threads = threads
        self.enc = ort.InferenceSession(
            os.path.join(path, encoder), so, providers=["CPUExecutionProvider"]
        )
        self.dec = ort.InferenceSession(
            os.path.join(path, decoder), so, providers=["CPUExecutionProvider"]
        )
        shared = _find(path, "embed.npy")
        self.embed = np.load(os.path.join(shared, "embed.npy")).astype(
            np.float32
        )  # kept rows, already scaled
        with open(os.path.join(shared, "keep_ids.json"), encoding="utf-8") as f:
            self.keep = np.array(json.load(f))
        self.row = {int(t): i for i, t in enumerate(self.keep)}
        self.sot = np.load(os.path.join(shared, "start_of_text.npy")).astype(np.float32)
        assets = _find(path, "tokenizer.json")
        self.filters = np.load(
            os.path.join(_find(path, "mel_filters.npy"), "mel_filters.npy")
        )
        self.tok = Tokenizer.from_file(os.path.join(assets, "tokenizer.json"))
        self.bos, self.eos = 2, 1

    @staticmethod
    def read_audio(a, sampling_rate=None):
        if isinstance(a, str):
            import soundfile as sf

            x, sr = sf.read(a, dtype="float32", always_2d=True)
            x = x.mean(1)
        else:
            x, sr = np.asarray(a, dtype=np.float32), (sampling_rate or RATE)
        if sr != RATE:
            import librosa

            x = librosa.resample(x, orig_sr=sr, target_sr=RATE)
        return np.ascontiguousarray(x, dtype=np.float32)

    def _listen(self, audio, sampling_rate=None):
        """sound [n, 640] for the writer, and every encoder layer [25, n, 1024] for the decision head."""
        x = self.read_audio(audio, sampling_rate)
        mel, n_valid = _log_mel(x, self.filters)
        n = sum(
            _post(min(CHUNK, n_valid - i * CHUNK)) for i in range(mel.shape[1] // CHUNK)
        )
        sound, layers = self.enc.run(
            None, {"mel": mel[None], "n_frames": np.array(n, dtype=np.int64)}
        )
        return sound[:n], layers[:, :n]

    def listen(self, audio, sampling_rate=None):
        return self._listen(audio, sampling_rate)[0]

    def _step(self, x, pos, pk, pv):
        return self.dec.run(
            None,
            {"x": x, "pos0": np.array(pos, dtype=np.int64), "past_k": pk, "past_v": pv},
        )

    def _write(self, sound, language=None, style="native", max_pieces=512):
        """Greedy transcript. Also returns the writer's states over the sound frames and start-of-text (for the head)."""
        parts = [self.embed[[self.row[self.bos]]], sound, self.sot[None]]
        if language is not None:
            ids = self.tok.encode(
                f"<{LANGUAGE_NAMES[language]} {style}>", add_special_tokens=False
            ).ids
            parts.append(self.embed[[self.row[i] for i in ids]])
        x = np.concatenate(parts).astype(np.float32)
        pk = np.zeros((18, 1, 0, 256), np.float32)
        pv = pk
        pos, out, states = 0, [], None
        limit = min(max_pieces, int(1.5 * sound.shape[0]) + 8)
        for _ in range(limit + 1):
            logits, pk, pv, hidden = self._step(x, pos, pk, pv)
            if states is None:
                states = hidden[:, 1 : sound.shape[0] + 2]
            pos += x.shape[0]
            j = int(np.argmax(logits))
            tok = int(self.keep[j])
            if tok == self.eos:
                break
            out.append(tok)
            if len(out) >= limit:
                break
            if _loop_length(out) > 0:
                out = _cut_loop(out)
                break
            x = self.embed[[j]]
        return clean_text(self.tok.decode(out, skip_special_tokens=False)), states

    def transcribe(
        self, audio, language=None, style="native", sampling_rate=None, max_pieces=512
    ):
        return self._write(
            self.listen(audio, sampling_rate), language, style, max_pieces
        )[0]

    # ---------------- decisions ----------------
    def _text_hidden(self, ids):
        x = self.embed[[self.row[self.bos]] + [self.row[i] for i in ids]].astype(
            np.float32
        )
        pk = np.zeros((18, 1, 0, 256), np.float32)
        return self._step(x, 0, pk, pk)[3][:, 1:]

    @property
    def head(self):
        if self._head is None:
            import importlib.util

            d = os.path.join(self.root, "decide")
            spec = importlib.util.spec_from_file_location(
                "hima_head_np", os.path.join(d, "head_np.py")
            )
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            self._head = mod.Head(
                d, mod.LiveText(self.tok, clean_text, self.keep), self._text_hidden
            )
        return self._head

    @property
    def questions(self):
        """The ready-made decisions, by name."""
        return self.head.questions

    def run(
        self, audio, questions=None, language=None, style="native", sampling_rate=None
    ):
        """One listen: {"text": transcript, "decisions": {...}}. questions: None (every ready-made decision),
        names from .questions, or your own {"q", "type", "options"} dicts."""
        sound, layers = self._listen(audio, sampling_rate)
        text, states = self._write(sound, language, style)
        return {
            "text": text,
            "decisions": self.head.decide(self.head.sound(layers, states), questions),
        }

    def decide(self, audio, questions=None, sampling_rate=None):
        """Decisions only (the writer reads the sound once, no transcript is written)."""
        sound, layers = self._listen(audio, sampling_rate)
        x = np.concatenate(
            [self.embed[[self.row[self.bos]]], sound, self.sot[None]]
        ).astype(np.float32)
        pk = np.zeros((18, 1, 0, 256), np.float32)
        states = self._step(x, 0, pk, pk)[3][:, 1:]
        return self.head.decide(self.head.sound(layers, states), questions)

    ask = decide
