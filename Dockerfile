# Builds the ridgehop MCP server image (stdio by default, or Streamable HTTP with --transport http).
# Terrain tiles are downloaded at runtime into RIDGEHOP_CACHE.
FROM python:3.12-slim

LABEL org.opencontainers.image.source="https://github.com/Joaquincuevas/ridgehop" \
      org.opencontainers.image.description="LoRa / Meshtastic link planning MCP server over real terrain (Copernicus GLO-30) and ITM." \
      org.opencontainers.image.licenses="MIT"

# rasterio's manylinux wheel bundles GDAL but links the system libexpat.
RUN apt-get update && apt-get install -y --no-install-recommends libexpat1 && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /usr/local/bin/uv

WORKDIR /app
COPY pyproject.toml uv.lock README.md LICENSE NOTICE ./
COPY src ./src
RUN uv pip install --system --no-cache .

ENV RIDGEHOP_CACHE=/tmp/ridgehop
EXPOSE 8000
ENTRYPOINT ["ridgehop"]
