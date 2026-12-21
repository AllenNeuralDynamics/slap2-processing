"""Multi-ROI registration for SLAP2 data."""

from typing import Sequence

from giant_python import register_multiroi, ExecutionOptions

from slap2_processing.motion_correction.settings import MotionCorrectionSettings


def _run_multiroi_registration(settings: MotionCorrectionSettings) -> None:
    """Register multi-ROI SLAP2 trials.

    Parameters
    ----------
    settings : MotionCorrectionSettings
        Settings for the motion correction step.
    """
    execution = ExecutionOptions(device=settings.device, max_workers=settings.gpu_workers, verbose=True)
    register_multiroi(settings.trial_table_path, execution=execution)


def main(argv: Sequence[str] | None = None) -> None:
    """Run the preprocessing step from command-line arguments.

    Parameters
    ----------
    argv : sequence of str, optional
        Arguments such as ``["--device=cuda"]``. Defaults to ``sys.argv[1:]``.
    """
    _run_multiroi_registration(MotionCorrectionSettings(_cli_parse_args=True if argv is None else list(argv)))