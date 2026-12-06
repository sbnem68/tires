FROM node:20-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/yarn.lock ./
RUN yarn install --frozen-lockfile --network-timeout 300000
COPY frontend/ ./
RUN yarn build

FROM python:3.12-slim
WORKDIR /srv
COPY backend/requirements.txt backend/
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/ backend/
COPY --from=web /web/build frontend/build
WORKDIR /srv/backend
CMD ["sh", "-c", "alembic upgrade head && python seed.py && python seed_hamilton_demo.py && uvicorn server:app --host 0.0.0.0 --port ${PORT:-8080}"]
