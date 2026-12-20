"""Tests for the boxes router."""

from fastapi.testclient import TestClient

from app.api.boxes import service
from app.main import app

# Not used as a context manager, so the MongoDB lifespan is not started.
client = TestClient(app)


def _package(package_id: int) -> dict:
    """Build a minimal valid package payload.

    Args:
        package_id: The id to assign to the package.

    Returns:
        dict: A package request body with unit dimensions and weight.
    """
    return {
        "id": package_id,
        "width": 1.0,
        "height": 1.0,
        "length": 1.0,
        "weight": 1.0,
    }


def test_unique_package_ids_are_accepted(monkeypatch):
    """Unique package ids that fit a box yield a 200 with a box count."""
    async def fits(self):
        """Stub validator that accepts every package."""
        return None

    monkeypatch.setattr(service.PackagesValidator, "too_big", fits)
    response = client.post("/boxes/required", json=[_package(1), _package(2)])

    assert response.status_code == 200
    assert "boxes_needed" in response.json()


def test_duplicate_package_ids_are_rejected():
    """Duplicate package ids are rejected with a 422 listing the ids."""
    response = client.post(
        "/boxes/required",
        json=[_package(1), _package(2), _package(1), _package(2), _package(3)],
    )

    assert response.status_code == 422
    assert response.json()["detail"] == (
        "Duplicate package ids are not allowed: [1, 2]"
    )


def test_package_too_big_is_rejected(monkeypatch):
    """A package too big for any box is rejected with a 422."""
    async def too_big(self):
        """Stub validator that always reports an oversized package."""
        raise service.PackageValidationError("Package too big for any box: 1")

    monkeypatch.setattr(service.PackagesValidator, "too_big", too_big)
    response = client.post("/boxes/required", json=[_package(1)])

    assert response.status_code == 422
    assert "too big" in response.json()["detail"]
