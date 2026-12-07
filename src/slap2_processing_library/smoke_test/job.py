"""Smoke test entry point: records staged inputs and library versions."""

import json
from collections.abc import Sequence
from importlib.metadata import version
from pathlib import Path

import giant_python
from pydantic_settings import BaseSettings


class SmokeTestSettings(BaseSettings):
    """Smoke test settings."""

    input_dir: Path = Path("/data")
    output_dir: Path = Path("/results")


def main(argv: Sequence[str] | None = None) -> None:
    """Write ``smoke_test.json`` to the output directory.

    Parameters
    ----------
    argv : sequence of str, optional
        Arguments such as ``["--input_dir=input"]``. Defaults to ``sys.argv[1:]``.
    """
    settings = SmokeTestSettings(_cli_parse_args=True if argv is None else list(argv))
    inputs = sorted(
        path.relative_to(settings.input_dir).as_posix()
        for path in settings.input_dir.rglob("*")
        if path.is_file()
    )
    manifest = {
        "inputs": inputs,
        "versions": {
            "slap2-processing-library": version("slap2-processing-library"),
            "giant-python": giant_python.__version__,
        },
    }
    settings.output_dir.mkdir(parents=True, exist_ok=True)
    (settings.output_dir / "smoke_test.json").write_text(json.dumps(manifest, indent=2) + "\n")
