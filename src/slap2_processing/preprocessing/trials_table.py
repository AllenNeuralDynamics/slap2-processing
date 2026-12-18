"""Preprocessing steps for SLAP2 data."""

from typing import Sequence

from giant_python.pipeline import build_trial_table_slap2

from slap2_processing.preprocessing.settings import PreprocessingSettings

TRIAL_TABLE_FILENAME = "trial_table.h5"


def _build_trials(settings: PreprocessingSettings) -> None:
    """Build a trials table (.h5) from raw SLAP2 .dat files.

    Parameters
    ----------
    settings : PreprocessingSettings
        Preprocessing settings containing input and output paths.

    Raises
    ------
    FileNotFoundError
        If no .dat files are found in the input directory, or if
        trial_table.h5 was not written to the output directory.
    """
    dat_files = list(settings.input_dir.glob("**/*.dat"))
    if not dat_files:
        raise FileNotFoundError(
            f"No directory containing .dat files was found in {settings.input_dir}"
        )
    dat_dir = dat_files[0].parent

    build_trial_table_slap2(dat_dir, settings.output_dir, max_duration_s=settings.max_duration)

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
