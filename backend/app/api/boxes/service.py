"""Business logic for shipping box calculations."""

from .schemas import PackageIn
from app.models.boxes_model import Box
from fastapi import HTTPException


async def count_boxes_needed(packages: list[PackageIn]) -> int:
    """Return how many shipping boxes are needed to ship ``packages``.

    Validates the packages (no duplicate ids, each fits in at least one box),
    then delegates the count to ``Packer``. Raises HTTP 422 if validation fails.
    """
    validator = PackagesValidator(packages)
    await validator.validate()
    packer_worker = Packer(packages)
    boxes_count = packer_worker.count_boxes_needed()
    return boxes_count


class PackagesValidator:
    def __init__(self, packages: list[PackageIn]) -> None:
        self.packages = packages

    async def validate(self) -> None:
        """Validate the package list; raise HTTP 422 on the first failure."""
        validation = self.duplicate_id()
        if validation["success"]:
            validation = await self.too_big()
        if not validation["success"]:
            raise HTTPException(status_code=422, detail=validation["message"])

    def duplicate_id(self):
        ids_list = [package.id for package in self.packages]
        ids_count = len(ids_list)
        ids_set = set(ids_list)
        ids_set_count = len(ids_set)
        validation_json = {"success": True, "message": "no duplicate ids"}
        if ids_set_count != ids_count:
            duplicates = {pid for pid in ids_list if ids_list.count(pid) > 1}
            validation_json["success"] = False
            validation_json["message"] = f"Duplicate package ids are not allowed: {duplicates}"
        return validation_json

    async def too_big(self) -> dict:
        """Check that every package fits in at least one box"""
        for package in self.packages:
            fits = await Box.find(
                Box.width >= package.width,
                Box.height >= package.height,
                Box.length >= package.length,
                Box.maxWeight >= package.weight,
            ).count()
            if fits == 0:
                return {
                    "success": False,
                    "message": f"Package {package.id} is too big for any box",
                }
        return {"success": True, "message": "all packages fit in a box"}


class Packer:
    """Return number of packing boxes needed to ship ``packages``."""

    def __init__(self, packages: list[PackageIn]) -> None:
        self.packages = packages

    def count_boxes_needed(self) -> int:
        """Return how many packing boxes are needed to ship ``packages``.
        PLACEHOLDER: no packing algorithm yet.
        Replace with real bin-packing against the ``Box`` collection.
        """
        return 3
