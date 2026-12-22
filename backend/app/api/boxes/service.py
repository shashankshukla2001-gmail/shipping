"""Business logic for shipping box calculations."""
from beanie import Link, PydanticObjectId

from .schemas import BoxCountOut, PackageIn, PackedBoxOut
from app.models.boxes_model import Box
from app.models.package_model import Package


class PackageValidationError(ValueError):
    """Raised when the submitted packages can't be shipped."""


class NoBoxTypesError(RuntimeError):
    """Raised when the database holds no box types to pack into."""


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

    async def count_boxes_needed(self) -> BoxCountOut:
        """Return the boxes needed to ship ``packages`` and their contents.

        Validates the packages, loads the boxes from the ``Box`` collection,
        resets the stored packages, saves the input packages, packs them and
        saves every box with its updated ``packages`` list.

        Returns:
            BoxCountOut: The opened boxes and the ids of unpacked packages.

        Raises:
            PackageValidationError: If package ids are duplicated.
            NoBoxTypesError: If the collection holds no box types.
        """
        check_duplicate_id(self.packages)
        box_types = await Box.find_all().to_list()
        if not box_types:
            raise NoBoxTypesError("No box types are configured")
        await self.reset_packages(box_types)
        self.saved_packages = await self.save_packages()
        result = self.pack_packages(box_types)
        for box_type in box_types:
            await box_type.save()
        return result

    async def reset_packages(self, box_types: list[Box]) -> None:
        """Delete all stored packages and empty every box's ``packages`` list.

        The emptied lists are written by the save after packing.

        Args:
            box_types: The boxes whose ``packages`` lists are cleared.
        """
        await Package.delete_all()
        for box_type in box_types:
            box_type.packages = []

    async def save_packages(self) -> dict[int, Package]:
        """Store the input packages and return them by package id.

        Ids are assigned here because ``insert_many`` does not set them.

        Returns:
            dict[int, Package]: The stored packages, keyed by package id.
        """
        saved = {
            package.id: Package(
                id=PydanticObjectId(),
                package_id=package.id,
                **package.model_dump(exclude={"id"}),
            )
            for package in self.packages
        }
        if saved:
            await Package.insert_many(list(saved.values()))
        return saved

    def get_volume(self, item: PackageIn | Box) -> float:
        """Return the volume of a package or an empty box.

        Args:
            item: The package or box type to measure.

        Returns:
            float: ``width * height * length``.
        """
        return item.width * item.height * item.length

    def has_room(self, spare_volume: float, spare_weight: float, package: PackageIn) -> bool:
        """Check whether a package fits in the given spare capacity.

        Only volume and weight are compared, not individual dimensions.

        Args:
            spare_volume: Volume still available.
            spare_weight: Weight still available.
            package: The package to place.

        Returns:
            bool: True if both the volume and the weight allow the package.
        """
        return spare_volume >= self.get_volume(package) and spare_weight >= package.weight

    def find_suitable_box(self, boxes, package):
        """Find the first box that can accommodate the package.

        Args:
            boxes: List of boxes to search.
            package: Package to be accommodated.

        Returns:
            The first suitable box, or None if no suitable box is found.
        """
        for box in boxes:
            if self.has_room(box.spare_volume, box.spare_weight, package):
                return box

        return None

    def get_new_box(self, ordered_types, package):
        """Find the first box type that can accommodate the package.

        The chosen box is removed from ``ordered_types`` so it is used once.

        Args:
            ordered_types: Box types to search.
            package: Package to be accommodated.

        Returns:
            The first suitable box type, or None if no suitable
            box type is found.
        """
        for box_type in ordered_types:
            if self.has_room(
                    self.get_volume(box_type),
                    box_type.maxWeight,
                    package,
            ):
                ordered_types.remove(box_type)
                return box_type

        return None

    def pack_packages(self, box_types: list[Box]) -> BoxCountOut:
        """Assign packages to boxes using First-Fit Decreasing.

        Packages are taken largest first. Each goes in the first open box it
        fits; if there is none, the smallest unused box that can hold it is
        opened. This is a heuristic, so the result may not be optimal.

        Args:
            box_types: The available boxes, each usable once. A link to every
                package placed in a box is added to its ``packages`` list.

        Returns:
            BoxCountOut: The opened boxes and the ids of unpacked packages.
        """

        # sorts package in descending order by volume and if two packages have same volume, the heavier package goes on the top
        ordered_packages = sorted(
            self.packages, key=lambda package: (self.get_volume(package), package.weight), reverse=True
        )

        ordered_types = sorted(
            box_types, key=lambda box_type: (self.get_volume(box_type), box_type.maxWeight, box_type.box)
        )

        boxes_by_name = {box_type.box: box_type for box_type in box_types}

        boxes: list[PackedBoxOut] = []
        unpacked: list[int] = []
        for package in ordered_packages:

            # Find the first box that can accommodate the package
            target = self.find_suitable_box(boxes, package)

            if target is None:
                box_type = self.get_new_box(ordered_types, package)
                if box_type is None:
                    unpacked.append(package.id)
                    continue
                target = PackedBoxOut(
                    box=box_type.box,
                    package_ids=[],
                    spare_volume=self.get_volume(box_type),
                    spare_weight=box_type.maxWeight,
                )
                boxes.append(target)

            boxes_by_name[target.box].packages.append(
                Link(self.saved_packages[package.id].to_ref(), Package)
            )
            target.package_ids.append(package.id)
            target.spare_volume -= self.get_volume(package)
            target.spare_weight -= package.weight

        return BoxCountOut(total_boxes=len(boxes), boxes=boxes, unpacked=unpacked)
