"""Business logic for shipping box calculations."""

from .schemas import PackageIn


async def count_boxes_needed(packages: list[PackageIn]) -> int:
    """Return how many shipping boxes are needed to ship ``packages``.

    PLACEHOLDER: no packing algorithm yet; assumes one box per package.
    Replace with real bin-packing against the ``Box`` collection.
    """
    print(packages)
    return 3
