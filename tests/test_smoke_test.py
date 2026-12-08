"""Tests for the smoke test entry point."""

import json
import subprocess
from pathlib import Path

import pytest

from slap2_processing_library.smoke_test import core
from slap2_processing_library.smoke_test.job import main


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
    assert manifest["resources"]["cpus"] >= 1
    assert set(manifest["versions"]) == {"slap2-processing-library", "giant-python", "torch"}
    log = json.loads(capsys.readouterr().out.splitlines()[0])
    assert log["event"] == "resources"
    assert log["cpus"] == manifest["resources"]["cpus"]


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
