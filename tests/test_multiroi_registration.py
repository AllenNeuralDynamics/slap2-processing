"""Tests for the multi-ROI registration motion correction step."""

from pathlib import Path
from unittest.mock import MagicMock

import pytest
from pydantic import ValidationError

from slap2_processing.motion_correction import multiroi_registration
from slap2_processing.motion_correction.multiroi_registration import main
from slap2_processing.motion_correction.settings import MotionCorrectionSettings


@pytest.fixture
def mock_giant(monkeypatch: pytest.MonkeyPatch) -> tuple[MagicMock, MagicMock]:
    """Replace the giant_python entry points with mocks.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Pytest monkeypatch fixture.

    Returns
    -------
    tuple of MagicMock
        The mocked ``register_multiroi`` and ``ExecutionOptions``.
    """
    register = MagicMock()
    execution_options = MagicMock()
    monkeypatch.setattr(multiroi_registration, "register_multiroi", register)
    monkeypatch.setattr(multiroi_registration, "ExecutionOptions", execution_options)
    return register, execution_options


def test_run_registration_passes_settings(
        mock_giant: tuple[MagicMock, MagicMock],
        tmp_path: Path
    ) -> None:
    """The trial table path and execution options come from the settings."""
    register, execution_options = mock_giant
    settings = MotionCorrectionSettings(
        _cli_parse_args=[], trial_table_path=tmp_path, device="cuda", gpu_workers=3
    )

    multiroi_registration._run_multiroi_registration(settings)

    execution_options.assert_called_once_with(device="cuda", max_workers=3, verbose=True)
    register.assert_called_once_with(tmp_path, execution=execution_options.return_value)


def test_main_parses_cli_arguments(mock_giant: tuple[MagicMock, MagicMock], tmp_path: Path) -> None:
    """Command-line arguments are parsed into the settings."""
    register, execution_options = mock_giant

    main([f"--trial_table_path={tmp_path}", "--device=cuda", "--gpu_workers=2"])

    execution_options.assert_called_once_with(device="cuda", max_workers=2, verbose=True)
    register.assert_called_once_with(tmp_path, execution=execution_options.return_value)


def test_main_reads_sys_argv_when_no_arguments(
    mock_giant: tuple[MagicMock, MagicMock], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """With ``argv=None`` the arguments come from ``sys.argv``."""
    register, execution_options = mock_giant
    monkeypatch.setattr("sys.argv", ["prog", f"--trial_table_path={tmp_path}", "--device=auto"])

    main()

    execution_options.assert_called_once_with(device="auto", max_workers=1, verbose=True)
    register.assert_called_once_with(tmp_path, execution=execution_options.return_value)


def test_main_rejects_invalid_gpu_workers(mock_giant: tuple[MagicMock, MagicMock]) -> None:
    """A non-integer worker count fails before registration runs."""
    register, _ = mock_giant

    with pytest.raises(ValidationError):
        main(["--gpu_workers=many"])

    register.assert_not_called()
