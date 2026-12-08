"""Write the staged inputs, compute resources and library versions to ``smoke_test.json``."""

import json
import os
import platform
import subprocess
from importlib.metadata import version
from pathlib import Path

import giant_python
import torch

from slap2_processing_library.smoke_test.settings import SmokeTestSettings

CGROUP_MEMORY_LIMITS = (
    Path("/sys/fs/cgroup/memory.max"),
    Path("/sys/fs/cgroup/memory/memory.limit_in_bytes"),
)
ENVIRONMENT_KEYS = (
    "AWS_BATCH_JOB_ID",
    "CUDA_VISIBLE_DEVICES",
    "NVIDIA_VISIBLE_DEVICES",
    "SLURM_CPUS_PER_TASK",
    "SLURM_JOB_GPUS",
    "SLURM_JOB_ID",
    "SLURM_MEM_PER_NODE",
)
NVIDIA_SMI_QUERY = (
    "nvidia-smi",
    "--query-gpu=name,memory.total,driver_version",
    "--format=csv,noheader",
)


def memory_limit_bytes() -> int | None:
    """Return the cgroup memory limit.

    Returns
    -------
    int or None
        Limit in bytes, or ``None`` when unlimited or unknown.
    """
    for path in CGROUP_MEMORY_LIMITS:
        if path.is_file():
            value = path.read_text().strip()
            return None if value == "max" else int(value)
    return None


def torch_gpus() -> list[dict]:
    """Return the GPUs visible to PyTorch.

    Returns
    -------
    list of dict
        Name and memory in bytes of each device.
    """
    return [
        {"name": properties.name, "memory_bytes": properties.total_memory}
        for properties in map(torch.cuda.get_device_properties, range(torch.cuda.device_count()))
    ]


def nvidia_smi() -> list[str]:
    """Return one ``nvidia-smi`` line per GPU visible to the driver.

    Returns
    -------
    list of str
        Name, memory and driver version per GPU; empty without a driver.
    """
    try:
        result = subprocess.run(NVIDIA_SMI_QUERY, capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return []
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def detect_resources() -> dict:
    """Describe the CPUs, memory and GPUs available to this process.

    Returns
    -------
    dict
        Resource report.
    """
    affinity = getattr(os, "sched_getaffinity", None)
    return {
        "hostname": platform.node(),
        "cpus": len(affinity(0)) if affinity else os.cpu_count(),
        "host_cpus": os.cpu_count(),
        "memory_limit_bytes": memory_limit_bytes(),
        "host_memory_bytes": os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES"),
        "gpus": torch_gpus(),
        "torch_cuda": torch.version.cuda,
        "nvidia_smi": nvidia_smi(),
        "environment": {key: os.environ[key] for key in ENVIRONMENT_KEYS if key in os.environ},
    }


def run(settings: SmokeTestSettings) -> None:
    """Log the resources as one JSON line and write ``smoke_test.json``.

    Parameters
    ----------
    settings : SmokeTestSettings
        Step settings.

    Raises
    ------
    RuntimeError
        If ``require_gpu`` is set and PyTorch sees no GPU.
    """
    resources = detect_resources()
    print(json.dumps({"event": "resources", **resources}), flush=True)
    inputs = sorted(
        path.relative_to(settings.input_dir).as_posix()
        for path in settings.input_dir.rglob("*")
        if path.is_file()
    )
    manifest = {
        "inputs": inputs,
        "resources": resources,
        "versions": {
            "slap2-processing-library": version("slap2-processing-library"),
            "giant-python": giant_python.__version__,
            "torch": torch.__version__,
        },
    }
    settings.output_dir.mkdir(parents=True, exist_ok=True)
    (settings.output_dir / "smoke_test.json").write_text(json.dumps(manifest, indent=2) + "\n")
    if settings.require_gpu and not resources["gpus"]:
        raise RuntimeError("require_gpu is set but PyTorch sees no GPU")
