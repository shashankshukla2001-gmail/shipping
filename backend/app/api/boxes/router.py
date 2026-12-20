"""HTTP routes for shipping boxes."""
from .service import NoBoxTypesError, Packer, PackageValidationError
from fastapi import APIRouter, HTTPException
from .schemas import BoxCountOut, BoxSchema, PackageIn
from app.models.boxes_model import Box

router = APIRouter(prefix="/boxes", tags=["boxes"])


@router.post("/required", response_model=BoxCountOut)
async def boxes_required(packages: list[PackageIn]) -> BoxCountOut:
    """Return the shipping boxes needed for the given packages.

    Args:
        packages: The packages to ship, parsed from the request body.

    Returns:
        BoxCountOut: The number of boxes, the packages in each, and the ids
            of packages that fit no box.

    Raises:
        HTTPException: 422 if package ids are duplicated; 503 if the database
            holds no box types.
    """
    packer_worker = Packer(packages)
    try:
        return await packer_worker.count_boxes_needed()
    except PackageValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except NoBoxTypesError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@router.post("/", response_model=BoxSchema, status_code=201)
async def create_box(box: Box):
    """Create a new box.

    Args:
        box: The box fields parsed from the request body.

    Returns:
        Box: The inserted box.

    Raises:
        HTTPException: 409 if a box with the same name already exists.
    """
    box_exist = await Box.find_one(Box.box == box.box)
    if box_exist:
        raise HTTPException(status_code=409, detail="box already exits")
    return await box.insert()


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
        Box: The matching box document.

    Raises:
        HTTPException: 404 if no box exists with the given name.
    """
    box = await Box.find_one(Box.box == box_name)
    if not box:
        raise HTTPException(status_code=404, detail="box not found")
    return box


@router.delete("/{box_name}", status_code=204)
async def delete_box(box_name: str):
    """Delete a box by its unique name.

    Args:
        box_name: Value of the unique ``box`` field of the box to delete.

    Raises:
        HTTPException: 404 if no box exists with the given name.
    """
    box = await Box.find_one(Box.box == box_name)
    if not box:
        raise HTTPException(status_code=404, detail="box not found")

    await box.delete()
