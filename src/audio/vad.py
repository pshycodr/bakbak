import numpy as np
from faster_whisper.vad import VadOptions, get_speech_timestamps

SAMPLE_RATE_16K = 16_000


def find_pause_split(
    audio_16k: np.ndarray,
    max_seconds: float = 15.0,
    min_silence_ms: int = 500,
) -> int | None:
    """Return a 16 kHz sample index to close the open chunk at a pause or max cap."""
    max_samples = int(max_seconds * SAMPLE_RATE_16K)
    if audio_16k.size < SAMPLE_RATE_16K:
        return None

    options = VadOptions(
        min_silence_duration_ms=min_silence_ms,
        max_speech_duration_s=max_seconds,
        speech_pad_ms=200,
    )
    segments = get_speech_timestamps(audio_16k, options, sampling_rate=SAMPLE_RATE_16K)

    if len(segments) >= 2:
        split = (segments[0]["end"] + segments[1]["start"]) // 2
        if split >= SAMPLE_RATE_16K:
            return int(split)
        return int(segments[0]["end"])

    if len(segments) == 1:
        end = int(segments[0]["end"])
        trailing_silence = audio_16k.size - end
        if trailing_silence >= int(min_silence_ms * SAMPLE_RATE_16K / 1000):
            return min(audio_16k.size, end + int(0.1 * SAMPLE_RATE_16K))

    if audio_16k.size >= max_samples:
        if segments and segments[0]["end"] >= SAMPLE_RATE_16K:
            return min(max_samples, int(segments[0]["end"]))
        return max_samples

    return None


def split_chunks_16k(
    audio_16k: np.ndarray,
    max_seconds: float = 15.0,
    min_silence_ms: int = 500,
) -> list[np.ndarray]:
    """Split 16 kHz audio into chunks of at most max_seconds at natural pauses."""
    if audio_16k.size == 0:
        return []

    max_samples = int(max_seconds * SAMPLE_RATE_16K)
    if audio_16k.size <= max_samples:
        return [audio_16k]

    chunks: list[np.ndarray] = []
    remaining = audio_16k
    while remaining.size > max_samples:
        split = find_pause_split(remaining, max_seconds, min_silence_ms)
        cut = split if split and split > 0 else max_samples
        chunks.append(remaining[:cut])
        remaining = remaining[cut:]
    if remaining.size > 0:
        chunks.append(remaining)
    return chunks


def trim_speech_16k(
    audio_16k: np.ndarray, min_speech_samples: int = 4_800
) -> np.ndarray:
    """Return concatenated speech segments, or empty if too little speech is present."""
    if audio_16k.size == 0:
        return audio_16k
    options = VadOptions(
        threshold=0.55,
        min_speech_duration_ms=300,
        speech_pad_ms=120,
    )
    segments = get_speech_timestamps(audio_16k, options, sampling_rate=SAMPLE_RATE_16K)
    if not segments:
        return np.empty(0, dtype=np.float32)
    voiced = np.concatenate(
        [
            audio_16k[max(0, int(seg["start"])) : min(audio_16k.size, int(seg["end"]))]
            for seg in segments
        ]
    )
    if voiced.size < min_speech_samples:
        return np.empty(0, dtype=np.float32)
    return voiced
