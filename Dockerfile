# Use a lightweight official Python base image
FROM python:3.11-slim

# Enforce clean runtime logging output behavior
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /workspace

# Install system utilities if compilation requirements happen to change
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy configuration files and resolve modules
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Copy internal logic base
COPY app/ ./app/

# Expose standard port mapping location
EXPOSE 8000

# Fire production server engine up using Uvicorn worker settings
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]