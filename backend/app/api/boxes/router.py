"""HTTP routes for shipping boxes."""

from fastapi import APIRouter, HTTPException

from .service import Packer, PackageValidationError
from .schemas import BoxCountOut, PackageIn

router = APIRouter(prefix="/boxes", tags=["boxes"])


@router.post("/required", response_model=BoxCountOut)
async def boxes_required(packages: list[PackageIn]) -> BoxCountOut:
    """Return the number of shipping boxes needed for the given packages."""
    packer_worker = Packer(packages)
    try:
        boxes_count = await packer_worker.count_boxes_needed()
    except PackageValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return BoxCountOut(boxes_needed=boxes_count)
