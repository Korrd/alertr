# syntax=docker/dockerfile:1

# CI passes the tag pinned to the digest it resolved, so every build in a
# run starts from the same image.
ARG BASE_IMAGE=python:3.15-slim
FROM ${BASE_IMAGE} AS base

# Install system dependencies, and apply Debian security updates the base
# image hasn't picked up yet
RUN apt-get update && apt-get upgrade -y && apt-get install -y --no-install-recommends \
    lvm2 \
    smartmontools \
    util-linux \
    systemd \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user for dashboard mode
RUN useradd --create-home --shell /bin/bash hsm

# Set working directory
WORKDIR /app

# Copy project files
COPY pyproject.toml LICENSE README.md ./
COPY homelab_storage_monitor/ ./homelab_storage_monitor/

# Install Python package, then drop pip: nothing uses it at runtime, and its
# vendored libraries (urllib3, msgpack, setuptools' pkg_resources) are a
# recurring source of scanner findings
RUN pip install --no-cache-dir -e . && pip uninstall -y pip

# Create data directory
RUN mkdir -p /var/lib/hsm && chown hsm:hsm /var/lib/hsm

# Create config directory
RUN mkdir -p /config

# Default environment
ENV TZ=UTC
ENV HSM_DB_PATH=/var/lib/hsm/hsm.sqlite

# Expose dashboard port
EXPOSE 8088

# Default entrypoint
ENTRYPOINT ["hsm"]

# Default command (show help)
CMD ["--help"]
