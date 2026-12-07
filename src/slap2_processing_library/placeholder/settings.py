"""Settings for the placeholder step."""

from pydantic import Field

from slap2_processing_library.steps import StepSettings


class PlaceholderSettings(StepSettings):
    """Settings for the placeholder step."""

    message: str = Field(
        default="placeholder", description="Text recorded in the manifest to trace a run."
    )
