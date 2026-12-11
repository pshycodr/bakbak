from dataclasses import dataclass


@dataclass(frozen=True)
class HardwareInfo:
    cpu_model: str
    physical_cores: int
    logical_cores: int
    total_ram_mb: int
    available_ram_mb: int
    has_nvidia_gpu: bool
    gpu_name: str
    disk_free_mb: int
