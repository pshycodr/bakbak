import os
import shutil
import subprocess
import sys
from pathlib import Path

from schemas.hardware import HardwareInfo
from schemas.models import RegistryEntry
from system.hardware_win32 import (
    read_cpu_info_win32,
    read_memory_mb_win32,
    read_nvidia_gpu_win32,
)


def _read_cpu_info() -> tuple[str, int, int]:
    if sys.platform == "win32":
        cpu = read_cpu_info_win32()
        return cpu.model, cpu.physical_cores, cpu.logical_cores
    logical = os.cpu_count() or 1
    model = "Unknown CPU"
    physical_ids: set[tuple[str, str]] = set()
    phys_id = "0"
    core_id = ""
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.exists():
        for line in cpuinfo.read_text(encoding="utf-8", errors="ignore").splitlines():
            if ":" not in line:
                if core_id:
                    physical_ids.add((phys_id, core_id))
                    core_id = ""
                continue
            key, val = (part.strip() for part in line.split(":", 1))
            if key == "model name" and model == "Unknown CPU":
                model = val
            elif key == "physical id":
                phys_id = val
            elif key == "core id":
                core_id = val
        if core_id:
            physical_ids.add((phys_id, core_id))
    physical = len(physical_ids) if physical_ids else max(1, logical // 2)
    return model, physical, logical


def _read_mem_mb() -> tuple[int, int]:
    if sys.platform == "win32":
        return read_memory_mb_win32()
    total_kb = 0
    avail_kb = 0
    meminfo = Path("/proc/meminfo")
    if meminfo.exists():
        for line in meminfo.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.startswith("MemTotal:"):
                total_kb = int(line.split()[1])
            elif line.startswith("MemAvailable:"):
                avail_kb = int(line.split()[1])
    if avail_kb == 0:
        avail_kb = total_kb
    return total_kb // 1024, avail_kb // 1024


def _read_nvidia_gpu() -> tuple[bool, str]:
    if sys.platform == "win32":
        return read_nvidia_gpu_win32()
    if not Path("/dev/nvidia0").exists():
        return False, ""
    exe = shutil.which("nvidia-smi")
    if not exe:
        return True, "NVIDIA GPU"
    try:
        out = subprocess.check_output(
            [exe, "--query-gpu=name", "--format=csv,noheader"],
            text=True,
            timeout=2,
        ).strip()
        return True, out.splitlines()[0] if out else "NVIDIA GPU"
    except (subprocess.SubprocessError, OSError):
        return True, "NVIDIA GPU"


def _existing_parent(path: Path) -> Path:
    cur = path.expanduser().resolve()
    while not cur.exists() and cur != cur.parent:
        cur = cur.parent
    return cur


def detect_hardware(models_dir: Path | None = None) -> HardwareInfo:
    cpu_model, physical, logical = _read_cpu_info()
    total_mb, avail_mb = _read_mem_mb()
    has_gpu, gpu_name = _read_nvidia_gpu()
    target = _existing_parent(models_dir or Path.home())
    free_mb = shutil.disk_usage(target).free // (1024 * 1024)
    return HardwareInfo(
        cpu_model=cpu_model,
        physical_cores=physical,
        logical_cores=logical,
        total_ram_mb=total_mb,
        available_ram_mb=avail_mb,
        has_nvidia_gpu=has_gpu,
        gpu_name=gpu_name,
        disk_free_mb=free_mb,
    )


def fits_pc(entry: RegistryEntry, hw: HardwareInfo) -> tuple[bool, str | None]:
    if entry.status == "unavailable":
        reason = entry.unavailable_reason or "Not available on this PC"
        return False, reason
    if entry.gpu_required and not hw.has_nvidia_gpu:
        return False, "Requires a dedicated NVIDIA GPU"
    if not entry.cpu_ok and not hw.has_nvidia_gpu:
        return False, "Requires GPU acceleration"
    max_ram_mb = int(hw.total_ram_mb * 0.75)
    if entry.est_ram_mb is not None and entry.est_ram_mb > max_ram_mb:
        return (
            False,
            f"Needs ~{entry.est_ram_mb} MB RAM (system has {hw.total_ram_mb} MB)",
        )
    return True, None
