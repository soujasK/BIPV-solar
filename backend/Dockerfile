FROM python:3.11-slim

# GDAL/GEOS/PROJ system libraries required by rasterio/geopandas/pyproj wheels.
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgdal-dev \
        libgeos-dev \
        libproj-dev \
        curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ .
COPY data/ /data/
COPY scripts/ /scripts/

ENV BUILDINGS_GEOJSON_PATH=/data/buildings.geojson \
    NASA_POWER_CLIMATOLOGY_PATH=/data/nasa_power_climatology_bhubaneswar.json \
    PYTHONUNBUFFERED=1

EXPOSE 8000

COPY infra/docker-entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
