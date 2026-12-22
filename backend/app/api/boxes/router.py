"""HTTP routes for shipping boxes."""
from typing import Annotated

from .service import NoBoxTypesError, Packer, PackageValidationError
from fastapi import APIRouter, Depends
from .schemas import BoxCountOut, BoxSchema, PackageIn
from app.dependencies.boxes_dependency import get_box_or_404
from app.errors import ApiError, error_responses
from app.models.boxes_model import Box

router = APIRouter(prefix="/boxes", tags=["boxes"])


@router.post("/required", response_model=BoxCountOut, responses=error_responses(422, 503))
async def boxes_required(packages: list[PackageIn]) -> BoxCountOut:
    """Return the shipping boxes needed for the given packages.

    Args:
        packages: The packages to ship, parsed from the request body.

    Returns:
        BoxCountOut: The number of boxes, the packages in each, and the ids
            of packages that fit no box.

    Raises:
        ApiError: 422 if package ids are duplicated; 503 if the database
            holds no box types.
    """
    packer_worker = Packer(packages)
    try:
        return await packer_worker.count_boxes_needed()
    except PackageValidationError as exc:
        raise ApiError(422, "duplicate_package_ids", str(exc)) from exc
    except NoBoxTypesError as exc:
        raise ApiError(503, "no_box_types", str(exc)) from exc


@router.post("/", response_model=BoxSchema, status_code=201, responses=error_responses(409, 422))
async def create_box(box: Box):
    """Create a new box.

    Args:
        box: The box fields parsed from the request body.

    Returns:
        Box: The inserted box.

    Raises:
        ApiError: 409 if a box with the same name already exists.
    """
    box_exist = await Box.find_one(Box.box == box.box)
    if box_exist:
        raise ApiError(409, "box_already_exists", "box already exists")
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


@router.get("/{box_name}", response_model=Box, responses=error_responses(404, 422))
async def get_box(box: Annotated[Box, Depends(get_box_or_404)]):
    """Fetch a single box by its unique name.

    Args:
        box: The box named in the path, resolved by ``get_box_or_404``.

    Returns:
        Box: The matching box document.

    Raises:
        ApiError: 404 if no box exists with the given name.
    """
    await box.fetch_all_links()
    return box


@router.delete("/{box_name}", status_code=204, responses=error_responses(404, 422))
async def delete_box(box: Annotated[Box, Depends(get_box_or_404)]):
    """Delete a box by its unique name.

    Args:
        box: The box named in the path, resolved by ``get_box_or_404``.

    Raises:
        ApiError: 404 if no box exists with the given name.
    """
    await box.delete()
