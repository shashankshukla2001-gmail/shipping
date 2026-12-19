"""HTTP routes for shipping boxes."""
from .service import Packer, PackageValidationError
from beanie import PydanticObjectId
from fastapi import APIRouter, HTTPException
from .schemas import BoxCountOut, BoxSchema, PackageIn
from app.models.boxes_model import Box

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


@router.post("/", response_model=BoxSchema, status_code=201)
async def create_box(payload: BoxSchema):
    """Create a new box.

    Args:
        payload: The box fields parsed from the request body.

    Returns:
        box: The inserted box.
    """
    return await Box(**payload.model_dump()).insert()


@router.get("/", response_model=list[BoxSchema])
async def list_boxes():
    """List all boxes as lightweight projections.

    Uses the ``BoxSchema`` projection so only the needed fields are
    fetched.

    Returns:
        list[BoxSchema]: All boxes in the collection.
    """
    all_box = Box.find_all()
    box_projection = all_box.project(BoxSchema)
    box_list = await box_projection.to_list()
    return box_list


@router.get("/{box_name}", response_model=BoxSchema)
async def get_box(box_name: str):
    """Fetch a single box by its unique name.

    Args:
        box_name: Value of the unique ``box`` field (e.g. ``"A"``).

    Returns:
        box: The matching box document.

    Raises:
        HTTPException: 404 if no box exists with the given name.
    """
    box = await Box.find_one(Box.box == box_name)
    if not box:
        raise HTTPException(status_code=404, detail="box not found")
    return box


@router.delete("/{box_name}", status_code=204)
async def delete_box(box_name: str):
    """Delete a box by its id.

    Args:
        box_name: ObjectId of the box to delete.

    Raises:
        HTTPException: 404 if no box exists with the given id.
    """
    box = await Box.find_one(Box.box == box_name)
    if not box:
        raise HTTPException(status_code=404, detail="box not found")

    await box.delete()
