"""Settings for the preprocessing step."""

from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class PreprocessingSettings(BaseSettings, cli_parse_args=True):
    """Preprocessing settings."""

    input_dir: Path = Field(
        default=Path("/data"),
        description="Directory containing the raw SLAP2 .dat and .meta files"
    )
    output_dir: Path = Field(
        default=Path("/results"),
        description="Directory where the trials table will be saved"
    )
    max_duration: Optional[float] = Field(
        default=None,
        description="Option to trim the trial table by limiting "
        "the maximum duration (s) of the trials",
    )
