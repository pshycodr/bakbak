import os
import sys
import unittest
from unittest.mock import patch

from system.post_process import PostProcessOptions, run_post_process


class PostProcessRunnerTests(unittest.TestCase):
    def test_disabled_or_empty_command_returns_original_text(self) -> None:
        disabled = PostProcessOptions(
            enabled=False, command=f"{sys.executable} -c 'print(123)'", timeout_ms=1000
        )
        self.assertEqual(run_post_process("hello", disabled, language="en"), "hello")

        empty_cmd = PostProcessOptions(enabled=True, command="   ", timeout_ms=1000)
        self.assertEqual(run_post_process("hello", empty_cmd, language="en"), "hello")

    def test_transforms_stdin_and_sets_language_and_strips_ld_library_path(
        self,
    ) -> None:
        script = (
            "import os, sys; "
            "data = sys.stdin.read(); "
            "lang = os.environ.get('BAKBAK_LANGUAGE', ''); "
            "has_ld = 'LD_LIBRARY_PATH' in os.environ; "
            "sys.stdout.write(f'{lang}:{has_ld}:{data.upper()}')"
        )
        command = f'{sys.executable} -c "{script}"'
        options = PostProcessOptions(enabled=True, command=command, timeout_ms=2000)
        with patch.dict(os.environ, {"LD_LIBRARY_PATH": "/bad/lib"}, clear=False):
            result = run_post_process("namaste", options, language="hi")
        self.assertEqual(result, "hi:False:NAMASTE")

    def test_falls_back_on_nonzero_exit_and_invalid_command(self) -> None:
        failing = PostProcessOptions(
            enabled=True,
            command=f"{sys.executable} -c 'import sys; sys.exit(2)'",
            timeout_ms=2000,
        )
        self.assertEqual(run_post_process("keep me", failing, language="bn"), "keep me")

        bad_quotes = PostProcessOptions(
            enabled=True, command='unterminated "quote', timeout_ms=2000
        )
        self.assertEqual(
            run_post_process("keep me", bad_quotes, language="ml"), "keep me"
        )

    def test_fallback_on_empty_behavior(self) -> None:
        empty_out_cmd = f"{sys.executable} -c ''"
        with_fallback = PostProcessOptions(
            enabled=True,
            command=empty_out_cmd,
            timeout_ms=2000,
            fallback_on_empty=True,
        )
        self.assertEqual(
            run_post_process("original", with_fallback, language="hi"), "original"
        )

        allow_empty = PostProcessOptions(
            enabled=True,
            command=empty_out_cmd,
            timeout_ms=2000,
            fallback_on_empty=False,
        )
        self.assertEqual(run_post_process("original", allow_empty, language="hi"), "")

    def test_timeout_and_cancellation_return_original(self) -> None:
        slow_cmd = f"{sys.executable} -c 'import time; time.sleep(5)'"
        timeout_opts = PostProcessOptions(
            enabled=True, command=slow_cmd, timeout_ms=150
        )
        self.assertEqual(
            run_post_process("original", timeout_opts, language="en"), "original"
        )

        cancel_opts = PostProcessOptions(
            enabled=True, command=slow_cmd, timeout_ms=5000
        )
        checks = 0

        def cancel_after_start() -> bool:
            nonlocal checks
            checks += 1
            return checks >= 2

        self.assertEqual(
            run_post_process(
                "original",
                cancel_opts,
                language="en",
                is_cancelled=cancel_after_start,
            ),
            "original",
        )


if __name__ == "__main__":
    unittest.main()
