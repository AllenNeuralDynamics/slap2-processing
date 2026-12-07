"""Write a manifest of the step's inputs, settings, and library versions."""

import json
from pathlib import Path

import giant_python

from slap2_processing_library.enums import Step
from slap2_processing_library.identity import library_version
from slap2_processing_library.placeholder.settings import PlaceholderSettings
from slap2_processing_library.steps import StepResult

MANIFEST_NAME = "placeholder.json"


def list_inputs(input_dir: Path) -> list[str]:
    """List the files under the input directory.

    Parameters
    ----------
    input_dir : Path
        Directory holding the step's input assets.

    Returns
    -------
    list of str
        POSIX paths relative to ``input_dir``, sorted. Empty when the directory is missing.
    """
    if not input_dir.is_dir():
        return []
    return sorted(
        path.relative_to(input_dir).as_posix() for path in input_dir.rglob("*") if path.is_file()
    )


def run(settings: PlaceholderSettings) -> StepResult:
    """Write ``placeholder.json`` to the output directory.

    Parameters
    ----------
    settings : PlaceholderSettings
        Validated step settings.

    Returns
    -------
    StepResult
        Outputs of the step.
    """
    settings.output_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "step": str(Step.PLACEHOLDER),
        "scan_mode": str(settings.scan_mode),
        "message": settings.message,
        "inputs": list_inputs(settings.input_dir),
        "versions": {
            "slap2-processing-library": library_version(),
            "giant-python": giant_python.__version__,
        },
    }
    (settings.output_dir / MANIFEST_NAME).write_text(json.dumps(manifest, indent=2) + "\n")
    return StepResult(
        step=Step.PLACEHOLDER,
        scan_mode=settings.scan_mode,
        output_dir=settings.output_dir,
        outputs=(Path(MANIFEST_NAME),),
    )
