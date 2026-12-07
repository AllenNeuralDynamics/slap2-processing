"""Entry point for the smoke test step."""

from collections.abc import Sequence

from slap2_processing_library.smoke_test.core import run
from slap2_processing_library.smoke_test.settings import SmokeTestSettings


def main(argv: Sequence[str] | None = None) -> None:
    """Run the smoke test step from command-line arguments.

    Parameters
    ----------
    argv : sequence of str, optional
        Arguments such as ``["--input_dir=input"]``. Defaults to ``sys.argv[1:]``.
    """
    run(SmokeTestSettings(_cli_parse_args=True if argv is None else list(argv)))
