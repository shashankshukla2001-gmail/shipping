FROM python:3.12

WORKDIR /code

COPY ./backend/requirements.txt ./requirements.txt

RUN pip install --no-cache-dir --upgrade -r ./requirements.txt

# The source lives in /code/app so the `app` package name used by the imports
# (e.g. `from app.api...`) does not depend on WORKDIR's name.
# In development, docker-compose.yml bind-mounts ../backend/app over /code/app.
COPY ./backend/app ./app

# Production default; docker-compose.yml overrides this with `fastapi dev` for hot reload.
CMD ["fastapi", "run", "app/main.py", "--host", "0.0.0.0", "--port", "8082"]
