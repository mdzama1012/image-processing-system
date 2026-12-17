#!/usr/bin/env bash
set -euo pipefail

# Configuration
LAYER_NAME="pillow-layer"
BUILD_DIR="layer"
DIST_DIR="dist"
PYTHON_VERSION="3.15"
PLATFORM="manylinux_2_28_x86_64"
PACKAGES=("pillow" "boto3")

# Clean up any previous build artifacts
rm -rf "$BUILD_DIR"

# Create build directory structure
mkdir -p "$BUILD_DIR/python"
mkdir -p "$DIST_DIR"

# Install dependencies into the layer directory
pip install --upgrade \
  --platform "$PLATFORM" \
  --implementation cp \
  --python-version "$PYTHON_VERSION" \
  --only-binary=:all: \
  --target "$BUILD_DIR/python" \
  "${PACKAGES[@]}"

# Zip the layer contents into dist/
( cd "$BUILD_DIR" && zip -r "../$DIST_DIR/${LAYER_NAME}.zip" python )

# Remove the temporary build directory
rm -rf "$BUILD_DIR"

echo "Layer created at $DIST_DIR/${LAYER_NAME}.zip"