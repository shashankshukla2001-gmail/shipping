"""Business logic for shipping box calculations."""

from .schemas import PackageIn
from app.models.boxes_model import Box

class PackageValidationError(ValueError):
    """Raised when the submitted packages can't be shipped."""


def check_duplicate_id(packages) -> None:
    ids_list = [package.id for package in packages]
    if len(set(ids_list)) != len(ids_list):
        duplicates = sorted({pid for pid in ids_list if ids_list.count(pid) > 1})
        raise PackageValidationError(f"Duplicate package ids are not allowed: {duplicates}")


async def check_too_big(packages) -> None:
    """Check that every package fits in at least one box."""
    for package in packages:
        fits = await Box.find(
            Box.width >= package.width,
            Box.height >= package.height,
            Box.length >= package.length,
            Box.maxWeight >= package.weight,
        ).count()
        if fits == 0:
            raise PackageValidationError(f"Package too big for any box: {package.id}")


class Packer:
    """Return number of packing boxes needed to ship ``packages``."""

    def __init__(self, packages: list[PackageIn]) -> None:
        self.packages = packages

    async def count_boxes_needed(self) -> int:
        """Return how many packing boxes are needed to ship ``packages``.
        PLACEHOLDER: no packing algorithm yet.
        Replace with real bin-packing against the ``Box`` collection.
        """
        check_duplicate_id(self.packages)
        await check_too_big(self.packages)

        return 3
