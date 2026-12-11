# Pose Party on a container host. The process listens on $PORT.
# Photos and the host PIN are written to $POSE_PARTY_DATA. Mount a persistent
# disk there, or they disappear when the container is replaced.
FROM python:3.12-slim-bookworm

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libegl1 \
        libgl1 \
        libgles2 \
        libglib2.0-0 \
        libgomp1 \
        libheif1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8080 \
    POSE_PARTY_DATA=/data

RUN mkdir -p /data
VOLUME ["/data"]
EXPOSE 8080

CMD ["python", "server.py"]
