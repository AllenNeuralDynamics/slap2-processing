"""Preprocessing steps for SLAP2 data"""

from pathlib import Path
from typing import Sequence

from giant_python.pipeline import build_trial_table_slap2

from slap2_processing.preprocessing.settings import PreprocessingSettings

TRIAL_TABLE_FILENAME = "trial_table.h5"


def _build_trials(settings: PreprocessingSettings) -> None:
    """Builds a trials table (.h5) from raw SLAP2 .dat files

    Parameters:
        settings (PreprocessingSettings): Preprocessing settings containing input and output paths.

    Raises:
        ValueError: If the returned trial table does not reference the configured
            input/output directories.
        FileNotFoundError: If the trial table file was not written to the output directory.
    """
    trial_table = build_trial_table_slap2(settings.input_dir, settings.output_dir, max_duration=settings.max_duration)

    datadr = Path(trial_table["datadr"])
    if datadr != settings.input_dir:
        raise ValueError(
            f"Trial table datadr {datadr} does not match settings.input_dir {settings.input_dir}"
        )

    savedr = Path(trial_table["savedr"])
    if savedr != settings.output_dir:
        raise ValueError(
            f"Trial table savedr {savedr} does not match settings.output_dir {settings.output_dir}"
        )

    trial_table_path = settings.output_dir / TRIAL_TABLE_FILENAME
    if not trial_table_path.is_file():
        raise FileNotFoundError(
            f"Expected trial table file {trial_table_path} was not found in the output directory"
        )

def main(argv: Sequence[str] | None = None) -> None:
    """Run the preprocessing step from command-line arguments.

    Parameters
    ----------
    argv : sequence of str, optional
        Arguments such as ``["--input_dir=input"]``. Defaults to ``sys.argv[1:]``.
    """
    _build_trials(PreprocessingSettings(_cli_parse_args=True if argv is None else list(argv)))
