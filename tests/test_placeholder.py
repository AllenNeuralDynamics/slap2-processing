"""Tests for the placeholder step."""

import json
from pathlib import Path

import giant_python

from slap2_processing_library import cli
from slap2_processing_library.enums import ScanMode, Step
from slap2_processing_library.identity import library_version
from slap2_processing_library.placeholder.core import MANIFEST_NAME, list_inputs
from slap2_processing_library.placeholder.job import main


def test_writes_manifest(tmp_path: Path) -> None:
    """The manifest records inputs, settings, and library versions."""
    input_dir = tmp_path / "input"
    (input_dir / "session").mkdir(parents=True)
    (input_dir / "session" / "data_description.json").write_text("{}")
    output_dir = tmp_path / "output"

    result = main([
        f"--input_dir={input_dir}",
        f"--output_dir={output_dir}",
        "--scan_mode=band_scan",
        "--message=smoke test",
    ])

    assert result.step is Step.PLACEHOLDER
    assert result.scan_mode is ScanMode.BAND_SCAN
    assert result.outputs == (Path(MANIFEST_NAME),)
    manifest = json.loads((output_dir / MANIFEST_NAME).read_text())
    assert manifest == {
        "step": "placeholder",
        "scan_mode": "band_scan",
        "message": "smoke test",
        "inputs": ["session/data_description.json"],
        "versions": {
            "slap2-processing-library": library_version(),
            "giant-python": giant_python.__version__,
        },
    }


def test_missing_input_dir_lists_nothing(tmp_path: Path) -> None:
    """A missing input directory yields no inputs."""
    assert list_inputs(tmp_path / "absent") == []


def test_dispatcher_runs_placeholder(tmp_path: Path) -> None:
    """``slap2 placeholder`` reaches the placeholder step, integration scans included."""
    result = cli.main([
        "placeholder",
        f"--input_dir={tmp_path}",
        f"--output_dir={tmp_path / 'output'}",
        "--scan_mode=integration",
    ])
    assert result.step is Step.PLACEHOLDER
    assert (tmp_path / "output" / MANIFEST_NAME).exists()
