#!/bin/bash
# Rebuilds landing/static/landing/splash.min.js from landing/src/ (three.js is tree-shaken into it).
# Needs esbuild: `npm i -g esbuild`, or set ESBUILD=/path/to/esbuild/bin/esbuild.  Run from anywhere.
set -e
cd "$(dirname "$0")"
ESBUILD="${ESBUILD:-esbuild}"
node "$ESBUILD" --version >/dev/null 2>&1 || ESBUILD_CMD="$ESBUILD" && ESBUILD_CMD="node $ESBUILD"
$ESBUILD_CMD src/splash.js --bundle --minify --format=esm --target=es2019 --legal-comments=eof \
  --outfile=static/landing/splash.min.js
