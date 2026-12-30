import logging
import os
import shlex
import signal
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass

from constants.settings import settings

LOGGER = logging.getLogger(__name__)

_POLL_INTERVAL_SECONDS = 0.05
_MAX_STDERR_LOG_CHARS = 200


@dataclass(frozen=True)
class PostProcessOptions:
    enabled: bool
    command: str
    timeout_ms: int
    fallback_on_empty: bool = True


def current_post_process_options() -> PostProcessOptions:
    return PostProcessOptions(
        enabled=settings.post_process_enabled,
        command=settings.post_process_command,
        timeout_ms=settings.post_process_timeout_ms,
        fallback_on_empty=settings.post_process_fallback_on_empty,
    )


def _subprocess_env(language: str) -> dict[str, str]:
    env = os.environ.copy()
    env.pop("LD_LIBRARY_PATH", None)
    env["BAKBAK_LANGUAGE"] = language.strip().lower() if language else "auto"
    return env


def _strip_matching_quotes(token: str) -> str:
    if len(token) >= 2 and token[0] == token[-1] and token[0] in ('"', "'"):
        return token[1:-1]
    return token


def _split_command(command: str, *, is_windows: bool | None = None) -> list[str]:
    use_windows = (os.name == "nt") if is_windows is None else is_windows
    if use_windows:
        parts = shlex.split(command, posix=False)
        return [_strip_matching_quotes(part) for part in parts]
    return shlex.split(command, posix=True)


def _start_process(argv: list[str], env: dict[str, str]) -> subprocess.Popen[bytes]:
    if os.name == "nt":
        creationflags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) | getattr(
            subprocess, "CREATE_NO_WINDOW", 0
        )
        return subprocess.Popen(
            argv,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            creationflags=creationflags,
        )
    return subprocess.Popen(
        argv,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
        start_new_session=True,
    )


def _terminate_process_group(process: subprocess.Popen[bytes]) -> None:
    if hasattr(os, "killpg"):
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except OSError:
            pass
    else:
        process.kill()
    try:
        process.communicate(timeout=1.0)
    except (subprocess.TimeoutExpired, OSError):
        pass


def _await_output(
    process: subprocess.Popen[bytes],
    payload: bytes,
    timeout_seconds: float,
    is_cancelled: Callable[[], bool] | None,
) -> tuple[bytes, bytes] | None:
    deadline = time.monotonic() + timeout_seconds
    pending_input: bytes | None = payload
    while True:
        if is_cancelled is not None and is_cancelled():
            LOGGER.info("Post-processing cancelled; terminating command")
            _terminate_process_group(process)
            return None
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            LOGGER.warning(
                "Post-processing command timed out after %.2fs", timeout_seconds
            )
            _terminate_process_group(process)
            return None
        slice_seconds = min(_POLL_INTERVAL_SECONDS, remaining)
        try:
            stdout_data, stderr_data = process.communicate(
                input=pending_input, timeout=slice_seconds
            )
            return stdout_data, stderr_data
        except subprocess.TimeoutExpired:
            pending_input = None


def run_post_process(
    text: str,
    options: PostProcessOptions | None = None,
    *,
    language: str = "",
    is_cancelled: Callable[[], bool] | None = None,
) -> str:
    active = options if options is not None else current_post_process_options()
    if not text or not active.enabled or not active.command.strip():
        return text
    if is_cancelled is not None and is_cancelled():
        return text

    try:
        argv = _split_command(active.command)
    except ValueError as error:
        LOGGER.warning("Invalid post-processing command: %s", error)
        return text
    if not argv:
        return text

    try:
        process = _start_process(argv, _subprocess_env(language))
    except OSError as error:
        LOGGER.warning("Failed to start post-processing command: %s", error)
        return text

    timeout_seconds = max(0.1, active.timeout_ms / 1000.0)
    result = _await_output(process, text.encode("utf-8"), timeout_seconds, is_cancelled)
    if result is None:
        return text

    stdout_bytes, stderr_bytes = result
    if process.returncode != 0:
        detail = stderr_bytes.decode("utf-8", errors="replace").strip()
        LOGGER.warning(
            "Post-processing command exited with %s: %s",
            process.returncode,
            detail[:_MAX_STDERR_LOG_CHARS],
        )
        return text

    transformed = stdout_bytes.decode("utf-8", errors="replace").strip()
    if not transformed and active.fallback_on_empty:
        LOGGER.warning(
            "Post-processing command returned empty output; keeping original"
        )
        return text
    return transformed
