"""Write the staged inputs, compute resources and library versions to ``smoke_test.json``."""

import json
import os
import platform
import subprocess
import urllib.request
from importlib.metadata import version
from pathlib import Path

import giant_python
import torch

from slap2_processing.smoke_test.settings import SmokeTestSettings

CPU_INFO = Path("/proc/cpuinfo")
CGROUP_CPU_MAX = Path("/sys/fs/cgroup/cpu.max")
CGROUP_V1_CPU_QUOTA = (
    Path("/sys/fs/cgroup/cpu/cpu.cfs_quota_us"),
    Path("/sys/fs/cgroup/cpu/cpu.cfs_period_us"),
)
CGROUP_MEMORY_LIMITS = (
    Path("/sys/fs/cgroup/memory.max"),
    Path("/sys/fs/cgroup/memory/memory.limit_in_bytes"),
)
ECS_METADATA_TIMEOUT_SECONDS = 2
ENVIRONMENT_KEYS = (
    "AWS_BATCH_CE_NAME",
    "AWS_BATCH_JOB_ATTEMPT",
    "AWS_BATCH_JOB_ID",
    "AWS_BATCH_JQ_NAME",
    "CO_CAPSULE_ID",
    "CO_COMPUTATION_ID",
    "CO_CPUS",
    "CO_MEMORY",
    "CO_PIPELINE_ID",
    "CUDA_VISIBLE_DEVICES",
    "NVIDIA_VISIBLE_DEVICES",
    "OMP_NUM_THREADS",
    "SLURM_CPUS_PER_TASK",
    "SLURM_JOB_GPUS",
    "SLURM_JOB_ID",
    "SLURM_JOB_PARTITION",
    "SLURM_MEM_PER_NODE",
)
NVIDIA_SMI_QUERY = (
    "nvidia-smi",
    "--query-gpu=name,memory.total,driver_version",
    "--format=csv,noheader",
)


def cpu_model() -> str | None:
    """Return the CPU model name.

    Returns
    -------
    str or None
        Model name from ``/proc/cpuinfo``, or ``None`` when unavailable.
    """
    if not CPU_INFO.is_file():
        return None
    for line in CPU_INFO.read_text().splitlines():
        key, _, value = line.partition(":")
        if key.strip() == "model name":
            return value.strip()
    return None


def cpu_quota() -> float | None:
    """Return the cgroup CPU quota in CPUs.

    Returns
    -------
    float or None
        CPUs the container may use, or ``None`` when unlimited or unknown.
    """
    if CGROUP_CPU_MAX.is_file():
        quota, period = CGROUP_CPU_MAX.read_text().split()
    elif all(path.is_file() for path in CGROUP_V1_CPU_QUOTA):
        quota, period = (path.read_text().strip() for path in CGROUP_V1_CPU_QUOTA)
    else:
        return None
    return None if quota in ("max", "-1") else int(quota) / int(period)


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


def ecs_task_limits() -> dict | None:
    """Return the CPU and memory limits from the ECS task metadata endpoint.

    AWS Batch on ECS, which Code Ocean pipelines use, exposes the endpoint in
    ``ECS_CONTAINER_METADATA_URI_V4``.

    Returns
    -------
    dict or None
        Task and container limits, or ``None`` outside ECS or when unreachable.
    """
    uri = os.environ.get("ECS_CONTAINER_METADATA_URI_V4")
    if not uri:
        return None
    try:
        with urllib.request.urlopen(f"{uri}/task", timeout=ECS_METADATA_TIMEOUT_SECONDS) as reply:
            task = json.load(reply)
    except (OSError, ValueError):
        return None
    return {
        "task": task.get("Limits"),
        "containers": [container.get("Limits") for container in task.get("Containers", [])],
    }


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

    ``environment`` and ``ecs_task_limits`` hold what the scheduler allocated
    (``CO_CPUS`` and ``CO_MEMORY`` from the pipeline, SLURM and AWS Batch variables);
    the other fields are what the process can see and what the container enforces.

    Returns
    -------
    dict
        Resource report.
    """
    affinity = getattr(os, "sched_getaffinity", None)
    return {
        "hostname": platform.node(),
        "cpu_model": cpu_model(),
        "cpus_visible": len(affinity(0)) if affinity else os.cpu_count(),
        "cpu_quota": cpu_quota(),
        "host_cpus": os.cpu_count(),
        "memory_limit_bytes": memory_limit_bytes(),
        "host_memory_bytes": os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES"),
        "ecs_task_limits": ecs_task_limits(),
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
            "slap2-processing": version("slap2-processing"),
            "giant-python": giant_python.__version__,
            "torch": torch.__version__,
        },
    }
    settings.output_dir.mkdir(parents=True, exist_ok=True)
    (settings.output_dir / "smoke_test.json").write_text(json.dumps(manifest, indent=2) + "\n")
    if settings.require_gpu and not resources["gpus"]:
        raise RuntimeError("require_gpu is set but PyTorch sees no GPU")
