"""Tests for the boxes router."""

import pytest
from fastapi.testclient import TestClient

from app.api.boxes import service
from app.api.boxes.schemas import BoxSchema
from app.main import app

# Not used as a context manager, so the MongoDB lifespan is not started.
client = TestClient(app)

# Same box types as docker/mongo-init/01-seed-boxes.js.
BOX_TYPES = [
    BoxSchema(box="A", width=150, height=150, length=150, maxWeight=1000),
    BoxSchema(box="B", width=100, height=200, length=100, maxWeight=1000),
    BoxSchema(box="C", width=300, height=400, length=300, maxWeight=3000),
]


class FakeBox:
    """Stand-in for the ``Box`` document that serves ``BOX_TYPES``."""

    @classmethod
    def find_all(cls):
        """Start a query over all box types."""
        return cls()

    def project(self, _schema):
        """Ignore the projection; ``BOX_TYPES`` already uses it."""
        return self

    async def to_list(self) -> list[BoxSchema]:
        """Return the box types."""
        return BOX_TYPES


@pytest.fixture(autouse=True)
def fake_box_types(monkeypatch):
    """Serve the seeded box types without a database."""
    monkeypatch.setattr(service, "Box", FakeBox)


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
        box: Name of the box type.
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
            id="one-of-each-box-type",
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
                _packed("B", [302], 1999000, 400),
                _packed("B", [303], 1999000, 400),
            ],
            [],
            id="split-by-weight",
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
                _packed("B", [402], 500000, 990),
                _packed("B", [403], 500000, 990),
            ],
            [],
            id="split-by-volume",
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


def test_missing_box_types_return_503(monkeypatch):
    """Packing without any configured box types is reported as a 503."""
    monkeypatch.setattr(f"{__name__}.BOX_TYPES", [])

    response = client.post("/boxes/required", json=[_package(901, 1, 1, 1, 1)])

    assert response.status_code == 503
    assert response.json() == {
        "error": {
            "code": "no_box_types",
            "message": "No box types are configured",
            "details": None,
        }
    }
