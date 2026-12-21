"""Application entry point for the Shipping API.

Creates the FastAPI application, wires up the MongoDB connection via
Beanie during the application lifespan (registering the ``Box`` document
model), registers the JSON error envelope handlers, and mounts the boxes
router.

Environment variables:
    MONGO_URL: Connection string for the MongoDB server.
    MONGO_DB_NAME: Name of the database to use.
"""

import os
from contextlib import asynccontextmanager

import motor.motor_asyncio
from beanie import init_beanie
from fastapi import FastAPI

from app.api.boxes.router import router as boxes_router
from app.errors import error_responses, register_error_handlers
from app.models.boxes_model import Box
from app.models.package_model import Package


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application startup and shutdown resources.

    On startup, connects to MongoDB and initializes Beanie with the
    document models so they are bound to their collections. On shutdown,
    closes the MongoDB client connection.

    Args:
        app: The FastAPI application instance (provided by FastAPI).

    Yields:
        None: Control is handed back to FastAPI while the app serves requests.

    Raises:
        KeyError: If the ``MONGO_URL`` or ``MONGO_DB_NAME`` environment
            variables are not set.
    """
    client = motor.motor_asyncio.AsyncIOMotorClient(os.environ["MONGO_URL"])
    await init_beanie(
        database=client[os.environ["MONGO_DB_NAME"]],
        document_models=[Box, Package],
    )
    yield
    # Application is shutting down; release the MongoDB connection.
    client.close()


app = FastAPI(lifespan=lifespan, responses=error_responses(500))
register_error_handlers(app)
app.include_router(boxes_router)


@app.get("/")
def read_root():
    """Health-check root endpoint.

    Returns:
        dict: A static greeting payload confirming the API is up.
    """
    return {"Hello": "World"}
