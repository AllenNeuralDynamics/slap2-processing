"""Tests for the build trials preprocessing step."""

from pathlib import Path

import pytest

from slap2_processing.preprocessing import trials_table
from slap2_processing.preprocessing.trials_table import TRIAL_TABLE_FILENAME, main


@pytest.fixture
def dat_dir(tmp_path: Path) -> Path:
    """Create input/slap2/dynamic_data holding a .dat file.

    Parameters
    ----------
    tmp_path : Path
        Test directory.

    Returns
    -------
    Path
        The directory containing the .dat file.
    """
    path = tmp_path / "input" / "slap2" / "dynamic_data"
    path.mkdir(parents=True)
    (path / "acquisition.dat").write_bytes(b"")
    return path


def run_main(tmp_path: Path, *args: str) -> None:
    """Run the main entry point.

    Parameters
    ----------
    tmp_path : Path
        Test directory.
    *args : str
        Extra command-line arguments.
    """
    main([f"--input_dir={tmp_path / 'input'}", f"--output_dir={tmp_path / 'output'}", *args])


def test_builds_trial_table_from_dat_directory(
    tmp_path: Path, dat_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The directory containing the .dat files is passed to GIAnT, not the input root."""
    calls = []

    def fake_build(datadr: Path, savedr: Path, **kwargs: float | None) -> None:
        """Record the call and write an empty trial table.

        Parameters
        ----------
        datadr : Path
            Directory containing the .dat files.
        savedr : Path
            Output directory.
        **kwargs
            Extra keyword arguments passed to the builder.
        """
        calls.append((datadr, savedr, kwargs))
        (savedr / TRIAL_TABLE_FILENAME).write_bytes(b"")

    monkeypatch.setattr(trials_table, "build_trial_table_slap2", fake_build)
    (tmp_path / "output").mkdir()

    run_main(tmp_path, "--max_duration=12.5")

    assert calls == [(dat_dir, tmp_path / "output", {"max_duration_s": 12.5})]


def test_max_duration_defaults_to_none(
    tmp_path: Path,
    dat_dir: Path,
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """Without ``--max_duration`` the trial table is not trimmed."""
    calls = []

    def fake_build(datadr: Path, savedr: Path, **kwargs: float | None) -> None:
        """Record the keyword arguments and write an empty trial table.

        Parameters
        ----------
        datadr : Path
            Directory containing the .dat files.
        savedr : Path
            Output directory.
        **kwargs
            Extra keyword arguments passed to the builder.
        """
        calls.append(kwargs)
        (savedr / TRIAL_TABLE_FILENAME).write_bytes(b"")

    monkeypatch.setattr(trials_table, "build_trial_table_slap2", fake_build)
    (tmp_path / "output").mkdir()

    run_main(tmp_path)

    assert calls == [{"max_duration_s": None}]


def test_no_dat_files_raises(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """An input directory without .dat files fails before GIAnT is called."""
    (tmp_path / "input" / "slap2" / "dynamic_data").mkdir(parents=True)
    (tmp_path / "input" / "slap2" / "dynamic_data" / "acquisition.meta").write_text("{}")
    monkeypatch.setattr(
        trials_table,
        "build_trial_table_slap2",
        lambda *args, **kwargs: pytest.fail("build_trial_table_slap2 should not be called"),
    )

    with pytest.raises(FileNotFoundError, match="No directory containing .dat files"):
        run_main(tmp_path)


def test_missing_trial_table_raises(
    tmp_path: Path,
    dat_dir: Path,
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """A run that does not write trial_table.h5 to the output directory fails."""
    monkeypatch.setattr(trials_table, "build_trial_table_slap2", lambda *args, **kwargs: None)
    (tmp_path / "output").mkdir()

    with pytest.raises(FileNotFoundError, match="Expected trial table file"):
        run_main(tmp_path)
