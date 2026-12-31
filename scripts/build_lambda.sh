#!/usr/bin/env bash
# Package the Lambda: app code plus Linux wheels of its dependencies.
set -euo pipefail
cd "$(dirname "$0")/../lambda"
rm -rf build && mkdir build
pip install -r requirements.txt --target build --platform manylinux2014_x86_64 \
  --implementation cp --python-version 3.12 --only-binary=:all: --quiet
cp -r app build/
echo "Lambda package ready in lambda/build"
