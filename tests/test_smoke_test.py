"""Tests for the smoke test entry point."""

import json
from pathlib import Path

from slap2_processing_library.smoke_test.job import main


def test_writes_manifest(tmp_path: Path) -> None:
    """The manifest lists staged inputs and library versions."""
    session = tmp_path / "input" / "session"
    session.mkdir(parents=True)
    (session / "data_description.json").write_text("{}")

    main([f"--input_dir={tmp_path / 'input'}", f"--output_dir={tmp_path / 'output'}"])

    manifest = json.loads((tmp_path / "output" / "smoke_test.json").read_text())
    assert manifest["inputs"] == ["session/data_description.json"]
    assert set(manifest["versions"]) == {"slap2-processing-library", "giant-python"}
