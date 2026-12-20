"""FastAPI dependencies for box endpoints."""

from fastapi import HTTPException

from app.models.boxes_model import Box


async def get_box_or_404(box_name: str) -> Box:
    """Fetch a single box by its unique name.

    Args:
        box_name: Value of the unique ``box`` field, taken from the path.

    Returns:
        Box: The matching box document.

    Raises:
        HTTPException: 404 if no box exists with the given name.
    """
    box = await Box.find_one(Box.box == box_name)
    if not box:
        raise HTTPException(status_code=404, detail="box not found")
    return box
