FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends gcc make libc6-dev && rm -rf /var/lib/apt/lists/*
WORKDIR /app
RUN pip install --no-cache-dir fastapi "uvicorn[standard]" pydantic
COPY backend/app backend/app
COPY backend/__init__.py backend/__init__.py
COPY dashboard dashboard
COPY qnx/sensor_agent qnx/sensor_agent
RUN cd qnx/sensor_agent && make host && useradd -m app && chown -R app /app
COPY deploy/entrypoint.sh /entrypoint.sh
USER app
ENV SENTINEL_DB=/tmp/sentinel.db SENTINEL_TCP_HOST=127.0.0.1 SENTINEL_DEMO_SCENARIO=degrading
EXPOSE 8000
CMD ["/entrypoint.sh"]
