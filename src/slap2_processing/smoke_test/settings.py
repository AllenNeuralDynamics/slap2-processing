"""Settings for the smoke test step."""

from pathlib import Path

from pydantic_settings import BaseSettings


class SmokeTestSettings(BaseSettings):
    """Smoke test settings."""

    input_dir: Path = Path("/data")
    output_dir: Path = Path("/results")
    require_gpu: bool = False
