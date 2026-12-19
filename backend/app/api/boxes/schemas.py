"""Request/response schemas for box endpoints."""

from pydantic import BaseModel, Field
from beanie import PydanticObjectId


class PackageIn(BaseModel):
    """A package to be shipped."""

    id: int
    width: float = Field(gt=0)
    height: float = Field(gt=0)
    length: float = Field(gt=0)
    weight: float = Field(gt=0)


class BoxCountOut(BaseModel):
    """Number of shipping boxes needed for a set of packages."""

    boxes_needed: int


class BoxSchema(BaseModel):
    """Lightweight projection of ``Box`` for list responses

    Attributes:
        box: Name of the box.
        width: Box width.
        height: Box height.
        length: Box length.
        maxWeight: Maximum weight the box can hold.
    """

    box: str = Field(min_length=1)
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    length: int = Field(gt=0)
    maxWeight: int = Field(gt=0)
