"""Tests for the smoke test entry point."""

import io
import json
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from slap2_processing.smoke_test import core
from slap2_processing.smoke_test.job import main


def run_smoke_test(tmp_path: Path, *args: str) -> dict:
    """Run the entry point on a one-file session and return the manifest.

    Parameters
    ----------
    tmp_path : Path
        Test directory.
    *args : str
        Extra command-line arguments.

    Returns
    -------
    dict
        Parsed ``smoke_test.json``.
    """
    session = tmp_path / "input" / "session"
    session.mkdir(parents=True)
    (session / "data_description.json").write_text("{}")
    main([f"--input_dir={tmp_path / 'input'}", f"--output_dir={tmp_path / 'output'}", *args])
    return json.loads((tmp_path / "output" / "smoke_test.json").read_text())


def test_writes_manifest(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    """The manifest lists inputs, resources and versions; resources are logged as JSON."""
    manifest = run_smoke_test(tmp_path)

    assert manifest["inputs"] == ["session/data_description.json"]
    assert manifest["resources"]["cpus_visible"] >= 1
    assert set(manifest["versions"]) == {"slap2-processing", "giant-python", "torch"}
    log = json.loads(capsys.readouterr().out.splitlines()[0])
    assert log["event"] == "resources"
    assert log["cpus_visible"] == manifest["resources"]["cpus_visible"]


def test_require_gpu_without_gpu_fails(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """``--require_gpu`` fails after writing the manifest when PyTorch sees no GPU."""
    monkeypatch.setattr(core, "torch_gpus", list)

    with pytest.raises(RuntimeError, match="no GPU"):
        run_smoke_test(tmp_path, "--require_gpu=true")
    assert (tmp_path / "output" / "smoke_test.json").is_file()


@pytest.mark.parametrize(("value", "expected"), [("8589934592", 8589934592), ("max", None)])
def test_memory_limit_bytes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, value: str, expected: int | None
) -> None:
    """The cgroup memory limit is read in bytes, and ``max`` means unlimited."""
    limit = tmp_path / "memory.max"
    limit.write_text(value + "\n")
    monkeypatch.setattr(core, "CGROUP_MEMORY_LIMITS", (tmp_path / "missing", limit))

    assert core.memory_limit_bytes() == expected


def test_memory_limit_bytes_unknown(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Without cgroup files the memory limit is unknown."""
    monkeypatch.setattr(core, "CGROUP_MEMORY_LIMITS", (tmp_path / "missing",))

    assert core.memory_limit_bytes() is None


def test_nvidia_smi_lines(monkeypatch: pytest.MonkeyPatch) -> None:
    """Each GPU reported by ``nvidia-smi`` becomes one line."""
    stdout = "NVIDIA A100-SXM4-40GB, 40960 MiB, 570.86\n\n"
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *args, **kwargs: subprocess.CompletedProcess(args, 0, stdout=stdout),
    )

    assert core.nvidia_smi() == ["NVIDIA A100-SXM4-40GB, 40960 MiB, 570.86"]


def test_nvidia_smi_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Without ``nvidia-smi`` no GPUs are reported."""

    def missing(*args: object, **kwargs: object) -> None:
        """Raise as if ``nvidia-smi`` were not installed.

        Parameters
        ----------
        *args : object
            Ignored.
        **kwargs : object
            Ignored.

        Raises
        ------
        FileNotFoundError
            Always.
        """
        raise FileNotFoundError("nvidia-smi")

    monkeypatch.setattr(subprocess, "run", missing)

    assert core.nvidia_smi() == []


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("processor\t: 0\nmodel name\t: Intel Xeon\n", "Intel Xeon"),
        ("processor\t: 0\n", None),
    ],
)
def test_cpu_model(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, text: str, expected: str | None
) -> None:
    """The CPU model comes from ``/proc/cpuinfo`` when it names one."""
    cpu_info = tmp_path / "cpuinfo"
    cpu_info.write_text(text)
    monkeypatch.setattr(core, "CPU_INFO", cpu_info)

    assert core.cpu_model() == expected


def test_cpu_model_unknown(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Without ``/proc/cpuinfo`` the CPU model is unknown."""
    monkeypatch.setattr(core, "CPU_INFO", tmp_path / "missing")

    assert core.cpu_model() is None


@pytest.mark.parametrize(("value", "expected"), [("200000 100000", 2.0), ("max 100000", None)])
def test_cpu_quota_v2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, value: str, expected: float | None
) -> None:
    """A cgroup v2 ``cpu.max`` gives the quota in CPUs, and ``max`` means unlimited."""
    cpu_max = tmp_path / "cpu.max"
    cpu_max.write_text(value + "\n")
    monkeypatch.setattr(core, "CGROUP_CPU_MAX", cpu_max)

    assert core.cpu_quota() == expected


@pytest.mark.parametrize(("quota", "expected"), [("50000", 0.5), ("-1", None)])
def test_cpu_quota_v1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, quota: str, expected: float | None
) -> None:
    """Cgroup v1 quota and period files give the quota in CPUs, and ``-1`` means unlimited."""
    (tmp_path / "quota").write_text(quota + "\n")
    (tmp_path / "period").write_text("100000\n")
    monkeypatch.setattr(core, "CGROUP_CPU_MAX", tmp_path / "missing")
    monkeypatch.setattr(core, "CGROUP_V1_CPU_QUOTA", (tmp_path / "quota", tmp_path / "period"))

    assert core.cpu_quota() == expected


def test_cpu_quota_unknown(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Without cgroup CPU files the quota is unknown."""
    monkeypatch.setattr(core, "CGROUP_CPU_MAX", tmp_path / "missing")
    monkeypatch.setattr(core, "CGROUP_V1_CPU_QUOTA", (tmp_path / "missing",))

    assert core.cpu_quota() is None


def test_ecs_task_limits(monkeypatch: pytest.MonkeyPatch) -> None:
    """Task and container limits are read from the ECS metadata endpoint."""
    task = {"Limits": {"CPU": 1, "Memory": 8192}, "Containers": [{"Limits": {"CPU": 1024}}]}
    requested = []

    def reply(url: str, timeout: float) -> io.BytesIO:
        """Return the task metadata for the requested URL.

        Parameters
        ----------
        url : str
            Requested URL.
        timeout : float
            Ignored.

        Returns
        -------
        io.BytesIO
            Task metadata as JSON.
        """
        requested.append(url)
        return io.BytesIO(json.dumps(task).encode())

    monkeypatch.setenv("ECS_CONTAINER_METADATA_URI_V4", "http://metadata")
    monkeypatch.setattr(urllib.request, "urlopen", reply)

    assert core.ecs_task_limits() == {
        "task": {"CPU": 1, "Memory": 8192},
        "containers": [{"CPU": 1024}],
    }
    assert requested == ["http://metadata/task"]


def test_ecs_task_limits_unreachable(monkeypatch: pytest.MonkeyPatch) -> None:
    """An unreachable metadata endpoint gives no limits."""

    def unreachable(url: str, timeout: float) -> None:
        """Raise as if the endpoint were down.

        Parameters
        ----------
        url : str
            Ignored.
        timeout : float
            Ignored.

        Raises
        ------
        urllib.error.URLError
            Always.
        """
        raise urllib.error.URLError("unreachable")

    monkeypatch.setenv("ECS_CONTAINER_METADATA_URI_V4", "http://metadata")
    monkeypatch.setattr(urllib.request, "urlopen", unreachable)

    assert core.ecs_task_limits() is None


def test_ecs_task_limits_outside_ecs(monkeypatch: pytest.MonkeyPatch) -> None:
    """Outside ECS there are no task limits."""
    monkeypatch.delenv("ECS_CONTAINER_METADATA_URI_V4", raising=False)

    assert core.ecs_task_limits() is None
