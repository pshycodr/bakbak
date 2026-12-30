import ctypes
import os
import platform
import shutil
import subprocess
from dataclasses import dataclass

_CPU_REGISTRY_PATH = r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
_CPU_NAME_VALUE = "ProcessorNameString"
_CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_BYTES_PER_MB = 1024 * 1024


class _MemoryStatusEx(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


@dataclass(frozen=True)
class CpuInfo:
    model: str
    physical_cores: int
    logical_cores: int


def read_cpu_info_win32() -> CpuInfo:
    logical = os.cpu_count() or 1
    model = ""
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, _CPU_REGISTRY_PATH) as key:
            raw_value, _ = winreg.QueryValueEx(key, _CPU_NAME_VALUE)
            if isinstance(raw_value, str):
                model = raw_value.strip()
    except (ImportError, OSError):
        model = ""
    if not model:
        model = platform.processor().strip() or "Unknown CPU"
    physical = max(1, logical // 2)
    return CpuInfo(model=model, physical_cores=physical, logical_cores=logical)


def read_memory_mb_win32() -> tuple[int, int]:
    windll = getattr(ctypes, "windll", None)
    if windll is None:
        return 0, 0
    status = _MemoryStatusEx()
    status.dwLength = ctypes.sizeof(_MemoryStatusEx)
    if not windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        return 0, 0
    total_mb = int(status.ullTotalPhys // _BYTES_PER_MB)
    avail_mb = int(status.ullAvailPhys // _BYTES_PER_MB)
    return total_mb, avail_mb or total_mb


def read_nvidia_gpu_win32() -> tuple[bool, str]:
    executable = shutil.which("nvidia-smi")
    if not executable:
        return False, ""
    try:
        output = subprocess.check_output(
            [executable, "--query-gpu=name", "--format=csv,noheader"],
            text=True,
            timeout=2,
            creationflags=_CREATE_NO_WINDOW,
        ).strip()
    except (subprocess.SubprocessError, OSError):
        return False, ""
    if not output:
        return False, ""
    return True, output.splitlines()[0].strip()
