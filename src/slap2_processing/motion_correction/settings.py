"""Settings for the motion correction step."""
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings


class MotionCorrectionSettings(BaseSettings, cli_parse_args=True):
    """Motion correction settings."""

    trial_table_path: Path = Field(
        default=Path("/data"),
        description="Directory containing the trial_table.h5 file"
    )
    device: str = Field(
        default="cpu",
        description="Device to use for motion correction ('auto', 'cpu', or 'cuda')"
    )
    gpu_workers: int = Field(
        default=1,
        description="Number of GPU workers to use for motion correction"
    )
