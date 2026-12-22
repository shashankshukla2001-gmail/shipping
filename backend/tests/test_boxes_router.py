"""Tests for the boxes router."""

import pytest
from bson import DBRef
from fastapi.testclient import TestClient

from app.api.boxes import service
from app.main import app

# Not used as a context manager, so the MongoDB lifespan is not started.
client = TestClient(app)

# Same boxes as docker/mongo-init/01-seed-boxes.js, as (box, width, height, length, maxWeight).
BOX_TYPES = [
    ("A", 150, 150, 150, 1000),
    ("B", 100, 200, 100, 1000),
    ("C", 300, 400, 300, 3000),
]


class FakeQuery:
    """Stand-in for a Beanie ``find_all()`` query."""

    def __init__(self, documents: list) -> None:
        """Hold the documents the query returns."""
        self.documents = documents

    async def to_list(self) -> list:
        """Return the documents."""
        return list(self.documents)


class FakeBox:
    """Stand-in for the ``Box`` document, stored in memory."""

    store: list["FakeBox"] = []

    def __init__(self, box: str, width: int, height: int, length: int, maxWeight: int) -> None:
        """Create an empty box that has not been saved yet."""
        self.box = box
        self.width = width
        self.height = height
        self.length = length
        self.maxWeight = maxWeight
        self.packages: list = []
        self.saved_packages: list = []
        self.saves = 0

    @classmethod
    def find_all(cls) -> FakeQuery:
        """Start a query over all stored boxes."""
        return FakeQuery(cls.store)

    async def save(self) -> "FakeBox":
        """Count the save and keep the links as they are at this moment."""
        self.saves += 1
        self.saved_packages = list(self.packages)
        return self


class FakePackage:
    """Stand-in for the ``Package`` document, stored in memory."""

    store: list["FakePackage"] = []

    def __init__(self, **fields) -> None:
        """Keep the document fields as attributes."""
        self.__dict__.update(fields)

    def to_ref(self) -> DBRef:
        """Return a reference to this package."""
        return DBRef("packages", self.id)

    @classmethod
    async def delete_all(cls) -> None:
        """Delete every stored package."""
        cls.store.clear()

    @classmethod
    async def insert_many(cls, documents: list["FakePackage"]) -> None:
        """Store the packages; like PyMongo, refuse an empty list."""
        if not documents:
            raise TypeError("documents must be a non-empty list")
        cls.store.extend(documents)


@pytest.fixture(autouse=True)
def fake_database(monkeypatch):
    """Serve the seeded boxes and an empty package collection without a database."""
    monkeypatch.setattr(FakeBox, "store", [FakeBox(*box) for box in BOX_TYPES])
    monkeypatch.setattr(FakePackage, "store", [])
    monkeypatch.setattr(service, "Box", FakeBox)
    monkeypatch.setattr(service, "Package", FakePackage)


def _stored_box(name: str) -> FakeBox:
    """Return the stored box with the given name."""
    return next(box for box in FakeBox.store if box.box == name)


def _linked_ids(box: FakeBox) -> list[int]:
    """Return the ids of the packages a box was saved with, resolved from the package store."""
    by_ref = {package.id: package.package_id for package in FakePackage.store}
    return [by_ref[link.ref.id] for link in box.saved_packages]


def _package(package_id: int, width: float, height: float, length: float, weight: float) -> dict:
    """Build a package payload.

    Args:
        package_id: The id to assign to the package.
        width: Package width.
        height: Package height.
        length: Package length.
        weight: Package weight.

    Returns:
        dict: A package request body.
    """
    return {
        "id": package_id,
        "width": width,
        "height": height,
        "length": length,
        "weight": weight,
    }


def _packed(box: str, package_ids: list[int], spare_volume: float, spare_weight: float) -> dict:
    """Build the expected response entry for an opened box.

    Args:
        box: Name of the box.
        package_ids: Ids of the packages in the box, in placement order.
        spare_volume: Volume left in the box.
        spare_weight: Weight the box can still take.

    Returns:
        dict: The expected ``PackedBoxOut`` as JSON.
    """
    return {
        "box": box,
        "package_ids": package_ids,
        "spare_volume": spare_volume,
        "spare_weight": spare_weight,
    }


@pytest.mark.parametrize(
    ("packages", "boxes", "unpacked"),
    [
        pytest.param(
            [
                _package(123, 10, 10, 10, 5),
                _package(125, 5, 5, 10, 10),
                _package(126, 20, 15, 10, 8),
                _package(127, 12.5, 8.4, 20.25, 2.75),
            ],
            [_packed("B", [126, 127, 123, 125], 1993623.75, 974.25)],
            [],
            id="small-packages-share-a-box",
        ),
        pytest.param(
            [
                _package(201, 300, 400, 290, 2950),
                _package(202, 150, 150, 140, 980),
                _package(203, 100, 190, 100, 990),
            ],
            [
                _packed("C", [201], 1200000, 50),
                _packed("A", [202], 225000, 20),
                _packed("B", [203], 100000, 10),
            ],
            [],
            id="one-of-each-box",
        ),
        pytest.param(
            [
                _package(301, 10, 10, 10, 600),
                _package(302, 10, 10, 10, 600),
                _package(303, 10, 10, 10, 600),
                _package(304, 10, 10, 10, 400),
            ],
            [
                _packed("B", [301, 304], 1998000, 0),
                _packed("A", [302], 3374000, 400),
                _packed("C", [303], 35999000, 2400),
            ],
            [],
            id="split-by-weight-into-larger-boxes",
        ),
        pytest.param(
            [
                _package(401, 100, 150, 100, 10),
                _package(402, 100, 150, 100, 10),
                _package(403, 100, 150, 100, 10),
                _package(404, 100, 50, 100, 10),
            ],
            [
                _packed("B", [401, 404], 0, 980),
                _packed("A", [402, 403], 375000, 980),
            ],
            [],
            id="split-by-volume-into-larger-boxes",
        ),
        pytest.param(
            [
                _package(501, 300, 400, 300, 3000),
                _package(502, 150, 150, 150, 1000),
                _package(503, 100, 200, 100, 1000),
            ],
            [
                _packed("C", [501], 0, 0),
                _packed("A", [502], 0, 0),
                _packed("B", [503], 0, 0),
            ],
            [],
            id="exact-fit",
        ),
        pytest.param(
            [
                _package(601, 300, 400, 301, 100),
                _package(602, 10, 10, 10, 3001),
                _package(603, 10, 10, 10, 5),
            ],
            [_packed("B", [603], 1999000, 995)],
            [601, 602],
            id="just-over-the-limit",
        ),
        pytest.param(
            [
                _package(701, 400, 400, 400, 500),
                _package(702, 50, 50, 50, 3500),
            ],
            [],
            [701, 702],
            id="nothing-fits",
        ),
        pytest.param(
            [
                _package(1101, 10, 10, 10, 3000),
                _package(1102, 10, 10, 10, 3000),
                _package(1103, 10, 10, 10, 5),
            ],
            [
                _packed("C", [1101], 35999000, 0),
                _packed("B", [1103], 1999000, 995),
            ],
            [1102],
            id="only-box-that-fits-is-used-up",
        ),
    ],
)
def test_packages_are_assigned_to_boxes(packages, boxes, unpacked):
    """Packages are packed into the expected boxes, or reported as unpacked."""
    response = client.post("/boxes/required", json=packages)

    assert response.status_code == 200
    assert response.json() == {
        "total_boxes": len(boxes),
        "boxes": boxes,
        "unpacked": unpacked,
    }


def test_each_box_is_opened_at_most_once():
    """More packages than boxes leaves the rest unpacked instead of reusing a box."""
    # By weight, B and A take one package each and C takes three: six don't fit.
    packages = [_package(package_id, 10, 10, 10, 1000) for package_id in range(1, 7)]

    response = client.post("/boxes/required", json=packages)

    assert response.status_code == 200
    body = response.json()
    assert [packed["box"] for packed in body["boxes"]] == ["B", "A", "C"]
    assert body["unpacked"] == [6]


def test_packed_packages_are_saved_and_linked_to_their_boxes():
    """Every submitted package is stored, and each box links to the packages it holds."""
    packages = [
        _package(1101, 10, 10, 10, 3000),
        _package(1102, 10, 10, 10, 3000),
        _package(1103, 10, 10, 10, 5),
    ]

    response = client.post("/boxes/required", json=packages)

    assert response.status_code == 200
    assert [package.package_id for package in FakePackage.store] == [1101, 1102, 1103]
    assert _linked_ids(_stored_box("C")) == [1101]
    assert _linked_ids(_stored_box("B")) == [1103]
    assert _linked_ids(_stored_box("A")) == []
    assert all(box.saves == 1 for box in FakeBox.store)


def test_saved_packages_keep_their_dimensions_and_weight():
    """Stored packages hold the submitted dimensions and weight."""
    package = _package(1, 12.5, 8.4, 20.25, 2.75)

    response = client.post("/boxes/required", json=[package])

    assert response.status_code == 200
    [saved] = FakePackage.store
    assert (saved.package_id, saved.width, saved.height, saved.length, saved.weight) == (
        1,
        12.5,
        8.4,
        20.25,
        2.75,
    )


def test_previous_run_is_cleared():
    """Packages from an earlier run are deleted and unused boxes are emptied."""
    old = FakePackage(id="old", package_id=999, width=1, height=1, length=1, weight=1)
    FakePackage.store.append(old)
    box_a = _stored_box("A")
    box_a.packages = box_a.saved_packages = ["link to package 999"]

    response = client.post("/boxes/required", json=[_package(1, 10, 10, 10, 5)])

    assert response.status_code == 200
    assert [package.package_id for package in FakePackage.store] == [1]
    assert box_a.saved_packages == []
    assert _linked_ids(_stored_box("B")) == [1]


def test_empty_request_opens_no_boxes_and_clears_previous_run():
    """An empty package list opens no boxes, and still clears the earlier run."""
    old = FakePackage(id="old", package_id=999, width=1, height=1, length=1, weight=1)
    FakePackage.store.append(old)
    box_a = _stored_box("A")
    box_a.packages = box_a.saved_packages = ["link to package 999"]

    response = client.post("/boxes/required", json=[])

    assert response.status_code == 200
    assert response.json() == {"total_boxes": 0, "boxes": [], "unpacked": []}
    assert FakePackage.store == []
    assert box_a.saved_packages == []


@pytest.mark.parametrize(
    ("packages", "duplicates"),
    [
        pytest.param(
            [
                _package(801, 10, 10, 10, 5),
                _package(802, 5, 5, 10, 10),
                _package(801, 20, 20, 20, 15),
            ],
            [801],
            id="one-duplicated-id",
        ),
        pytest.param(
            [_package(package_id, 1, 1, 1, 1) for package_id in (1, 2, 1, 2, 3)],
            [1, 2],
            id="several-duplicated-ids",
        ),
    ],
)
def test_duplicate_package_ids_are_rejected(packages, duplicates):
    """Duplicate package ids are rejected with a 422 listing the ids."""
    response = client.post("/boxes/required", json=packages)

    assert response.status_code == 422
    assert response.json() == {
        "error": {
            "code": "duplicate_package_ids",
            "message": f"Duplicate package ids are not allowed: {duplicates}",
            "details": None,
        }
    }


def test_non_positive_package_ids_are_rejected():
    """Package ids of 0 or below are rejected by schema validation with a 422."""
    packages = [_package(package_id, 1, 1, 1, 1) for package_id in (3, 0, -2)]

    response = client.post("/boxes/required", json=packages)

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert [(item["loc"], item["type"]) for item in error["details"]] == [
        (["body", 1, "id"], "greater_than"),
        (["body", 2, "id"], "greater_than"),
    ]


@pytest.mark.parametrize(
    "packages",
    [
        pytest.param([_package(1, 1, 1, 1, 1), _package(1, 1, 1, 1, 1)], id="duplicate-ids"),
        pytest.param([_package(0, 1, 1, 1, 1)], id="non-positive-id"),
    ],
)
def test_rejected_request_changes_nothing(packages):
    """A rejected request leaves the stored packages and boxes untouched."""
    old = FakePackage(id="old", package_id=999, width=1, height=1, length=1, weight=1)
    FakePackage.store.append(old)

    response = client.post("/boxes/required", json=packages)

    assert response.status_code == 422
    assert FakePackage.store == [old]
    assert all(box.saves == 0 for box in FakeBox.store)


def test_missing_box_types_return_503(monkeypatch):
    """Packing without any stored boxes is reported as a 503 and deletes nothing."""
    monkeypatch.setattr(FakeBox, "store", [])
    old = FakePackage(id="old", package_id=999, width=1, height=1, length=1, weight=1)
    FakePackage.store.append(old)

    response = client.post("/boxes/required", json=[_package(901, 1, 1, 1, 1)])

    assert response.status_code == 503
    assert response.json() == {
        "error": {
            "code": "no_box_types",
            "message": "No box types are configured",
            "details": None,
        }
    }
    assert FakePackage.store == [old]
