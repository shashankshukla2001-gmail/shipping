# shipping

A REST API that works out which shipping boxes are needed for a set of packages. It is built with FastAPI and MongoDB (through Beanie) and runs in Docker Compose.

## Get the code

> **The latest code is not on `main` yet.** All current changes are in this branch of the [public repository](https://github.com/shashankshukla2001-gmail/shipping):
> [`1-set-up-base-project-structure-fastapi-mongodb-backend-docker-compose`](https://github.com/shashankshukla2001-gmail/shipping/tree/1-set-up-base-project-structure-fastapi-mongodb-backend-docker-compose)

**Option 1: Clone only this branch**

```bash
git clone --single-branch -b 1-set-up-base-project-structure-fastapi-mongodb-backend-docker-compose \
  https://github.com/shashankshukla2001-gmail/shipping.git
cd shipping
```

**Option 2: Fetch the branch in an existing clone**

```bash
git fetch origin 1-set-up-base-project-structure-fastapi-mongodb-backend-docker-compose
git switch 1-set-up-base-project-structure-fastapi-mongodb-backend-docker-compose
```

## Build, run and test

You need Docker with Compose v2, and ports 8082 and 27017 free. Run all commands from the repository root.

**Build and run**

```shell
docker compose -f docker/docker-compose.yml up --build -d
```

- API: http://localhost:8082
- Interactive API docs: http://localhost:8082/docs

On first start, MongoDB is seeded with box types A, B and C from `docker/mongo-init/01-seed-boxes.js`. Source code is mounted into the container, but the app does not auto-reload. Restart it after a code change:

```shell
docker compose -f docker/docker-compose.yml restart backend
```

**Test**

The tests use fake box types, so they don't need the database:

```shell
docker compose -f docker/docker-compose.yml run --build --rm --no-deps backend python -m pytest
```

Use `python -m pytest` rather than `pytest`, which can't import the `app` package.

**Stop**

```shell
docker compose -f docker/docker-compose.yml down
```

Add `-v` to also delete the database. It is seeded again on the next start.

## API

| Method | Path | Description |
| --- | --- | --- |
| POST | `/boxes/required` | Work out the boxes needed for a list of packages |
| GET | `/boxes/` | List box types |
| POST | `/boxes/` | Create a box type |
| GET | `/boxes/{box_name}` | Get a box type |
| DELETE | `/boxes/{box_name}` | Delete a box type |

Example body for `POST /boxes/required`:

```json
[
  {"id": 1, "width": 10, "height": 10, "length": 10, "weight": 5},
  {"id": 2, "width": 400, "height": 400, "length": 400, "weight": 500}
]
```

Response with the seeded box types, where package 2 is too big for any box:

```json
{
  "total_boxes": 1,
  "boxes": [
    {"box": "B", "package_ids": [1], "spare_volume": 1999000, "spare_weight": 995}
  ],
  "unpacked": [2]
}
```

## Approach

Packing uses the **First-Fit Decreasing** heuristic:

1. Sort packages by volume, largest first. Ties go to the heavier package.
2. Put each package in the first open box with enough spare volume and weight.
3. If there is none, open the smallest box type that can hold the package.
4. If no box type can hold it, list its id in `unpacked`.

Key design decisions:

- **Box types live in MongoDB**, so they can be changed through the API without a code change.
- **Packing logic is separate from HTTP code.** `service.py` does the packing and `router.py` maps its errors to HTTP statuses.
- **Packages that don't fit don't fail the request.** The rest are still packed.
- **All errors share one JSON format**, `{"error": {"code", "message", "details"}}`, with a stable `code` that clients can check.

## Assumptions

- A package fits if the box has enough spare volume and weight. Individual dimensions are not compared.
- Packages and boxes use the same units for size and weight.
- Every box type is in unlimited supply, and boxes themselves weigh nothing.
- Package ids are unique within a request. Duplicates are rejected with a 422.
- Packages are not stored; each request is independent.

## Trade-offs and limitations

- **Volume-only fit:** this keeps packing simple and fast, but a long, thin package can be assigned to a box it would not physically fit in.
- **Heuristic, not optimal:** First-Fit Decreasing is fast and predictable, but may use more boxes than necessary. Opening the smallest suitable box keeps boxes small, not necessarily few.
- **No request size limit:** packing time can grow quadratically with the number of packages.
- **Duplicate box names:** the API checks for the name before inserting. If two identical requests arrive together, the unique index still prevents a duplicate, but one client gets a 500 instead of a 409.
- **Demo setup only:** the API has no authentication, and the credentials in `docker/.env` are committed for convenience.
- **Test coverage:** tests cover packing and error handling, but not the box create, list, get and delete behaviour or a real database.

## Future improvements

- Check dimensions and rotation, then move to true 3D packing.
- Add integration tests against MongoDB, and run tests and linting in CI.
- Return a 409 when simultaneous requests create the same box.
- Add authentication, secret management and a request size limit.
- Add an endpoint to update box types, and a health check that includes the database.
