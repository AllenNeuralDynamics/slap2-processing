"""Write the staged inputs and library versions to ``smoke_test.json``."""

import json
from importlib.metadata import version

import giant_python

from slap2_processing_library.smoke_test.settings import SmokeTestSettings


def run(settings: SmokeTestSettings) -> None:
    """Write ``smoke_test.json`` to the output directory.

    Parameters
    ----------
    settings : SmokeTestSettings
        Step settings.
    """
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
