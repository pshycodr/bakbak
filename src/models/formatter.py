import os
import re
from typing import cast

from huggingface_hub import hf_hub_download
from llama_cpp import Llama
from llama_cpp.llama_types import CreateCompletionResponse

from constants.settings import settings
from models.auto_style import Style, decide
from models.catalog import (
    ModelNotInstalledError,
    get_model_specs,
    resolve_model_file,
)

REPO = "superwhisper/s1-mini-GGUF"
FILE = "s1-mini-q4_k_m.gguf"
CTX = 2048
THREADS = 4
MAX_NEW_TOKENS = 1024
CHUNK_WORDS = 200
MIN_RATIO, MAX_RATIO = 0.4, 1.5  # input / output words


SYSTEM_PROMPT = (
    "You are a text normalizer for speech-to-text transcripts. The input begins "
    "with a control line specifying the styling, structure, and context settings; "
    "clean the transcript to match those settings and output only the cleaned text."
)

PROMPT_TEMPLATE = (
    "<|im_start|>system\n{system}<|im_end|>\n"
    "<|im_start|>user\n{user}<|im_end|>\n"
    "<|im_start|>assistant\n<think>\n\n</think>\n\n"
)


def model_path() -> str:
    from models.download.storage import resolve_model_dir as resolve_registry_dir
    from models.registry import get_entry, load_registry

    entry = get_entry(load_registry(), "s1-mini")
    if entry is not None:
        managed_dir = resolve_registry_dir(settings.models_dir, entry)
        if managed_dir is not None:
            candidate = managed_dir / FILE
            if candidate.is_file():
                return str(candidate)
    spec = get_model_specs()["s1-mini"]
    resolved = resolve_model_file(settings.models_dir, spec, FILE)
    if resolved is not None:
        return str(resolved)
    try:
        return hf_hub_download(REPO, FILE, local_files_only=True)
    except OSError as exc:
        raise ModelNotInstalledError("Model not installed. Open settings.") from exc


def chunk_text(text: str, limit: int) -> list[str]:
    chunks, current = [], []
    for sentence in re.split(r"(?<=[.!?])\s+", text.strip()):
        words = sentence.split()
        if current and len(current) + len(words) > limit:
            chunks.append(" ".join(current))
            current = []
        current.extend(words)
        while len(current) > limit:  # no punctuation to split on
            chunks.append(" ".join(current[:limit]))
            current = current[limit:]
    if current:
        chunks.append(" ".join(current))
    return chunks


class S1Formatter:
    def __init__(
        self,
        style: Style | None = None,
        threads: int = THREADS,
        preload: bool = True,
    ):
        self._style = style
        self._threads = min(threads, os.cpu_count() or threads)
        self._llm: Llama | None = None
        if preload:
            self.load()

    def load(self) -> Llama:
        if self._llm is None:
            self._llm = Llama(
                model_path=model_path(),
                n_ctx=CTX,
                n_threads=self._threads,
                n_threads_batch=self._threads,
                n_gpu_layers=0,  # CPU only
                verbose=False,
            )
        return self._llm

    def unload(self) -> None:
        if self._llm is not None:
            self._llm.close()
            self._llm = None

    def format(self, text: str, style: Style | None = None) -> str:
        if not text.strip():
            return text
        if style is None and self._style is None:
            style, text = decide(text)
        else:
            style = style or self._style or Style()
        results = []
        for chunk in chunk_text(text, CHUNK_WORDS):
            try:
                cleaned = self._run(chunk, style)
            except (RuntimeError, ValueError) as error:
                print(f"S1 Mini failed, using raw text: {error}")
                cleaned = ""
            results.append(cleaned if self._plausible(chunk, cleaned) else chunk)
        return ("\n" if style.structure == "lists" else " ").join(results)

    def _run(self, chunk: str, style: Style) -> str:
        llm = self.load()
        prompt = PROMPT_TEMPLATE.format(
            system=SYSTEM_PROMPT, user=f"{style.control_line()}\n{chunk}"
        )

        # special=True so <|im_start|> etc. become real tokens, not literal text.
        tokens = llm.tokenize(prompt.encode(), add_bos=False, special=True)
        n_in = len(llm.tokenize(chunk.encode(), add_bos=False))
        room = CTX - len(tokens) - 8
        if room < 16:
            return ""  # doesn't fit; the caller keeps the input
        # stream=False (the default) returns a full response, not an iterator.
        out = llm.create_completion(
            tokens,
            max_tokens=min(MAX_NEW_TOKENS, int(n_in * 1.6) + 48, room),
            # Greedy, set explicitly so no sampling or repeat penalty applies.
            temperature=0.0,
            top_k=1,
            top_p=1.0,
            min_p=0.0,
            repeat_penalty=1.0,
            stop=["<|im_end|>"],
            stream=False,
        )
        response = cast(CreateCompletionResponse, out)
        return response["choices"][0]["text"].strip()

    @staticmethod
    def _plausible(before: str, after: str) -> bool:
        """Guard against empty output, rambling and summarizing."""
        n_before, n_after = len(before.split()), len(after.split())
        if n_after == 0:
            return False
        if n_before < 8:  # too short for a ratio to mean anything
            return True
        return MIN_RATIO <= n_after / n_before <= MAX_RATIO
