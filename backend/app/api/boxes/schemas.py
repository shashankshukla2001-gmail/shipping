"""Request/response schemas for box endpoints."""

from pydantic import BaseModel, Field
from beanie import PydanticObjectId


class PackageIn(BaseModel):
    """A package to be shipped."""

    id: int = Field(gt=0)
    width: float = Field(gt=0)
    height: float = Field(gt=0)
    length: float = Field(gt=0)
    weight: float = Field(gt=0)


class PackedBoxOut(BaseModel):
    """An opened box and the packages placed in it.

    Attributes:
        box: Name of the box type.
        package_ids: Ids of the packages in the box, in placement order.
        spare_volume: Volume left in the box.
        spare_weight: Weight the box can still take.
    """

    box: str
    package_ids: list[int]
    spare_volume: float
    spare_weight: float


class BoxCountOut(BaseModel):
    """Shipping boxes needed for a set of packages, and their contents.

    Attributes:
        total_boxes: Number of boxes opened.
        boxes: The opened boxes, in the order they were opened.
        unpacked: Ids of packages that fit no box type, even an empty one.
    """

    total_boxes: int
    boxes: list[PackedBoxOut]
    unpacked: list[int]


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
