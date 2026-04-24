#!/usr/bin/env bash
# ==============================================================================
# Title: BIMv3 Container Bootstrap Script (v1.3.6)
# Author: Nathanael Sheean
# Description:
#     Secure Docker build and run script for the BIMv3 Adaptive AI API.
#     Uses docker-compose by default, with --direct flag fallback for raw Docker.
# ==============================================================================

set -e

# --------------------------
# Parameters
# --------------------------
IMAGE_NAME="bimv3_pipeline"
ENV_FILE=".env"
MODEL_VOLUME_HOST="$(pwd)/data/Simulated_IoT_historical/DeepQ/models"
MODEL_VOLUME_CONTAINER="/app/models"
CONTAINER_PORT=8501

# --------------------------
# Optional flags
# --------------------------
USE_DIRECT=false
DETACH=false

for arg in "$@"; do
    case "$arg" in
        --detach)
            DETACH=true
            ;;
        --direct)
            USE_DIRECT=true
            ;;
    esac
done

# --------------------------
# Enable BuildKit (recommended)
# --------------------------
export DOCKER_BUILDKIT=1

# --------------------------
# Validate .env file and model volume
# --------------------------
if [ ! -f "$ENV_FILE" ]; then
    echo "[ERROR] .env file not found in project root."
    exit 1
fi

if [ ! -d "$MODEL_VOLUME_HOST" ]; then
    echo "[ERROR] Model volume not found at: $MODEL_VOLUME_HOST"
    exit 1
fi

# --------------------------
# Docker Compose Mode (default)
# --------------------------
if [ "$USE_DIRECT" = false ]; then
    echo "[BIMv3] Building and running with docker-compose..."
    docker-compose build

    if [ "$DETACH" = true ]; then
        docker-compose up -d
        echo "[BIMv3] Container running in detached mode at http://localhost:$CONTAINER_PORT"
    else
        docker-compose up
    fi

    exit 0
fi

# --------------------------
# Raw Docker Run Mode (fallback)
# --------------------------
echo "[BIMv3] Building Docker image manually..."
docker build -t "$IMAGE_NAME" -f Dockerfile .

if [ "$DETACH" = true ]; then
    echo "[BIMv3] Running container in detached mode..."
    docker run -d \
        --env-file "$ENV_FILE" \
        -v "$MODEL_VOLUME_HOST":"$MODEL_VOLUME_CONTAINER":ro \
        -p "$CONTAINER_PORT":"$CONTAINER_PORT" \
        --name "${IMAGE_NAME}_container" \
        --restart unless-stopped \
        --security-opt no-new-privileges:true \
        --user "$(id -u):$(id -g)" \
        "$IMAGE_NAME"
else
    echo "[BIMv3] Running container in interactive mode..."
    docker run -it --rm \
        --env-file "$ENV_FILE" \
        -v "$MODEL_VOLUME_HOST":"$MODEL_VOLUME_CONTAINER":ro \
        -p "$CONTAINER_PORT":"$CONTAINER_PORT" \
        --security-opt no-new-privileges:true \
        --user "$(id -u):$(id -g)" \
        "$IMAGE_NAME"
fi
