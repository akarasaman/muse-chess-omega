# MUSE CHESS OMEGA — Stockfish integration phase 1

## Contents
- `web/index.html`
- `web/app.js`
- `web/style.css`

## Deployment
Replace the three files in the repository's `web/` directory with these files, preserving the paths.

## Engine
This build starts Stockfish.js 19.0.1 Lite Single from unpkg in a Web Worker:
`https://unpkg.com/stockfish@19.0.1/bin/stockfish-19-lite-single.js`

(jsDelivr refuses the stockfish package for exceeding its size limit.)
A Worker must be same-origin, so `web/app.js` starts it from a Blob that
`importScripts` the engine, and passes the matching `.wasm` URL in the
worker URL's `#hash`, which is where stockfish.js looks for it.
This is a single-threaded lite engine intended to avoid SharedArrayBuffer / cross-origin-isolation requirements on static hosting.

## Controls
- Human plays White.
- Stockfish plays Black.
- Search is limited to depth 14 (v0.3a depth test; v0.2 used depth 12).
- Undo removes the last full turn when possible.
- Reset returns to the initial position.

## Important
This project depends on external CDN availability and an internet connection.
Stockfish is GPL-3.0. Keep its license and attribution notices when distributing.
