#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")"
npm ci --no-audit --no-fund
node_modules/.bin/esbuild src/main.tsx --bundle --minify --jsx=automatic '--external:/*.woff' '--external:/*.webp' --outfile=public/client.js --define:process.env.NODE_ENV='"production"' --target=es2022
node_modules/.bin/esbuild src/server.ts --bundle --platform=node --format=esm --target=node24 --outfile=server.mjs
