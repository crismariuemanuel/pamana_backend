from pydantic import BaseModel, Field, ConfigDict


class CauseBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    short_description: str = Field(
        ...,
        min_length=1,
        max_length=255,
        alias="shortDescription",
        serialization_alias="shortDescription",
    )
    long_description: str = Field(
        ...,
        min_length=1,
        alias="longDescription",
        serialization_alias="longDescription",
    )
    # Store either a public URL or a data URL (base64) for the image
    image_url: str = Field(
        ...,
        alias="imageUrl",
        serialization_alias="imageUrl",
    )
    target: float = Field(..., gt=0)


class CauseCreate(CauseBase):
    """Payload used to create a cause. Raised is set server-side to 0."""
    model_config = ConfigDict(populate_by_name=True)


class CauseResponse(CauseBase):
    id: int
    raised: float
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

