"""Settings for the motion correction step."""

from enum import StrEnum
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings

class MotionCorrectionSettings(BaseSettings, cli_parse_args=True):
    """Motion correction settings."""

    input_dir: Path = Field(
        default=Path("/data"),
        description="Directory containing the raw SLAP2 .dat and .meta files"
    )
    output_dir: Path = Field(
        default=Path("/results"),
        description="Directory where the trials table will be saved"
    )
    device: str = Field(
        default="cpu",
        description="Device to use for motion correction ('auto', 'cpu', or 'cuda')"
    )
    gpu_workers: int = Field(
        default=1,
        description="Number of GPU workers to use for motion correction"
    )