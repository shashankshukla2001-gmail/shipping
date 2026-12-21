"""Beanie document model for packages.

Defines the ``Package`` document persisted in the ``packages`` MongoDB collection.
"""

from beanie import Document, Indexed
from pydantic import Field


class Package(Document):
    """
    A package with its dimensions and weight.
    """

    package_id: Indexed(int, unique=True) = Field(gt=0)
    width: float = Field(gt=0)
    height: float = Field(gt=0)
    length: float = Field(gt=0)
    weight: float = Field(gt=0)

    class Settings:
        """Beanie collection configuration for the ``Package`` document."""

        name = "packages"  # MongoDB collection name
