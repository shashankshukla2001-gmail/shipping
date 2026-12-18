"""Beanie document model for shipping boxes.

Defines the ``Box`` document persisted in the ``boxes`` MongoDB collection.
"""

from beanie import Document, Indexed
from pydantic import Field


class Box(Document):
    """A shipping box with its dimensions and weight limit."""

    box: Indexed(str, unique=True) = Field(min_length=1)
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    length: int = Field(gt=0)
    maxWeight: int = Field(gt=0)

    class Settings:
        """Beanie collection configuration for the ``Box`` document."""

        name = "boxes"  # MongoDB collection name
