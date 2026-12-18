"""HTTP routes for shipping boxes."""

from fastapi import APIRouter

from . import service
from .schemas import BoxCountOut, PackageIn

router = APIRouter(prefix="/boxes", tags=["boxes"])


@router.post("/required", response_model=BoxCountOut)
async def boxes_required(packages: list[PackageIn]) -> BoxCountOut:
    """Return the number of shipping boxes needed for the given packages."""
    boxes_count = await service.count_boxes_needed(packages)
    return BoxCountOut(boxes_needed=boxes_count)
