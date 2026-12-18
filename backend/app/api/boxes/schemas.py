"""Request/response schemas for box endpoints."""

from pydantic import BaseModel, Field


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
