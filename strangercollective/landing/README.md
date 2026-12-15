# landing: the splash page at `/`

A three.js animation of the Stranger Collective mark: a cube of lattice edges that grows out from the origin,
with "SC" carved through it as a tunnel along the cube diagonal (so the isometric start view reads as a negative).

- `src/splash.js` is the readable source; `src/three.module.js` is three.js r160 (MIT).
- `static/landing/splash.min.js` is the built bundle the page loads. Rebuild after editing the source: `bash landing/build.sh`.
- The SC shape is taken from the heavy strokes of the original 2D SVG splash (`SC_SEGMENTS` in the source).
- Query options for testing: `?theme=light`, `?n=16` (lattice resolution), `?seed=7`, `?speed=2`, `?t=3.5` (freeze a frame),
  `?debug=mask`. Click or press `r` to replay. `prefers-reduced-motion` shows the finished still.
