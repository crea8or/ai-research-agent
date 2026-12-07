From python:3.15.2-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY tests ./tests
COPY alembic.ini ./alembic.ini
COPY migrations ./migrations
COPY pytest.ini ./pytest.ini
COPY docker-entrypoint.sh ./docker-entrypoint.sh

EXPOSE 8000

CMD ["sh", "./docker-entrypoint.sh"]

