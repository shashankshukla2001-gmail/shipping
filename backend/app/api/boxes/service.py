"""Business logic for shipping box calculations."""

from .schemas import PackageIn
from app.models.boxes_model import Box

class PackageValidationError(ValueError):
    """Raised when the submitted packages can't be shipped."""


def check_duplicate_id(packages) -> None:
    """Check that no two packages share the same id.

    Args:
        packages: The packages to check; each must have an ``id`` attribute.

    Raises:
        PackageValidationError: If any package id appears more than once.
    """
    ids_list = [package.id for package in packages]
    if len(set(ids_list)) != len(ids_list):
        duplicates = sorted({pid for pid in ids_list if ids_list.count(pid) > 1})
        raise PackageValidationError(f"Duplicate package ids are not allowed: {duplicates}")


async def check_too_big(packages) -> None:
    """Check that every package fits in at least one box.

    Args:
        packages: The packages to check; each must have ``width``,
            ``height``, ``length``, ``weight`` and ``id`` attributes.

    Raises:
        PackageValidationError: If a package exceeds the dimensions or
            maximum weight of every box in the collection.
    """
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
    """Calculates the number of packing boxes needed to ship packages.

    Attributes:
        packages: The packages to be shipped.
    """

    def __init__(self, packages: list[PackageIn]) -> None:
        """Initialize the packer.

        Args:
            packages: The packages to be shipped.
        """
        self.packages = packages

    async def count_boxes_needed(self) -> int:
        """Return how many packing boxes are needed to ship ``packages``.

        PLACEHOLDER: no packing algorithm yet; after validation it returns
        a fixed value. Replace with real bin-packing against the ``Box``
        collection.

        Returns:
            int: The number of boxes needed.

        Raises:
            PackageValidationError: If package ids are duplicated or a
                package is too big for any box.
        """
        check_duplicate_id(self.packages)
        await check_too_big(self.packages)


        return 3
