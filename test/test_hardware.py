import unittest

from schemas.hardware import HardwareInfo
from schemas.models import ModelStatus, RegistryEntry, RegistrySource
from system.hardware import detect_hardware, fits_pc


def _dummy_entry(
    *,
    est_ram_mb: int | None = 500,
    gpu_required: bool = False,
    cpu_ok: bool = True,
    status: ModelStatus = "experimental",
    unavailable_reason: str = "",
) -> RegistryEntry:
    return RegistryEntry(
        id="dummy",
        name="Dummy",
        vendor="Test",
        family="Dummy",
        category="transcription",
        description="Test model",
        source=RegistrySource("huggingface", "test/dummy", "a" * 40),
        files=(),
        total_bytes=0,
        backend="whisper",
        precision="int8",
        params_m=100.0,
        languages=("en",),
        modes=("offline",),
        license="MIT",
        commercial_use=True,
        gated=False,
        est_ram_mb=est_ram_mb,
        ram_source="estimated",
        cpu_ok=cpu_ok,
        gpu_required=gpu_required,
        live_preview=True,
        max_audio_seconds=30,
        needs_language_hint=False,
        status=status,
        unavailable_reason=unavailable_reason,
        notes="",
        info_url="https://huggingface.co/test/dummy",
    )


class HardwareTests(unittest.TestCase):
    def test_detect_hardware_returns_sane_values(self) -> None:
        hw = detect_hardware()
        self.assertGreater(hw.physical_cores, 0)
        self.assertGreaterEqual(hw.logical_cores, hw.physical_cores)
        self.assertGreater(hw.total_ram_mb, 512)
        self.assertGreater(hw.disk_free_mb, 0)

    def test_fits_pc_rejects_gpu_required_without_gpu(self) -> None:
        hw = HardwareInfo("i5", 4, 12, 15000, 8000, False, "", 50000)
        ok, reason = fits_pc(_dummy_entry(gpu_required=True), hw)
        self.assertFalse(ok)
        self.assertIn("GPU", reason or "")

    def test_fits_pc_accepts_gpu_required_with_gpu(self) -> None:
        hw = HardwareInfo("i5", 4, 12, 15000, 8000, True, "RTX", 50000)
        ok, reason = fits_pc(_dummy_entry(gpu_required=True, est_ram_mb=2000), hw)
        self.assertTrue(ok)
        self.assertIsNone(reason)

    def test_fits_pc_rejects_excessive_ram(self) -> None:
        hw = HardwareInfo("i5", 4, 12, 8000, 4000, False, "", 50000)
        ok, reason = fits_pc(_dummy_entry(est_ram_mb=7000), hw)
        self.assertFalse(ok)
        self.assertIn("RAM", reason or "")

    def test_fits_pc_rejects_unavailable_status(self) -> None:
        hw = HardwareInfo("i5", 4, 12, 32000, 24000, True, "RTX", 50000)
        ok, reason = fits_pc(
            _dummy_entry(status="unavailable", unavailable_reason="No ONNX build"), hw
        )
        self.assertFalse(ok)
        self.assertEqual(reason, "No ONNX build")
