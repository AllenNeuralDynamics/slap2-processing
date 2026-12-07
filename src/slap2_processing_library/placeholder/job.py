"""Entry point for the placeholder step."""

from collections.abc import Sequence

from slap2_processing_library.placeholder.core import run
from slap2_processing_library.placeholder.settings import PlaceholderSettings
from slap2_processing_library.steps import StepResult, parse_settings


def main(argv: Sequence[str] | None = None) -> StepResult:
    """Run the placeholder step from command-line arguments.

    Parameters
    ----------
    argv : sequence of str, optional
        Arguments such as ``["--message=smoke test"]``. Defaults to ``sys.argv[1:]``.

    Returns
    -------
    StepResult
        Outputs of the step.
    """
    return run(parse_settings(PlaceholderSettings, argv))
