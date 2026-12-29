# Animation System (`v3.6.0`)

All motion in `index.html` uses CSS transforms/opacity only and respects `@media (prefers-reduced-motion: reduce)`.

## Tokens
- `--transition-fast`: `150ms cubic-bezier(0.22, 1, 0.36, 1)`
- `--transition-normal`: `250ms cubic-bezier(0.22, 1, 0.36, 1)`
- `--transition-smooth`: `350ms cubic-bezier(0.22, 1, 0.36, 1)`
- `--transition-slow`: `500ms cubic-bezier(0.22, 1, 0.36, 1)`

## Active Animations
- **Hero SVG sparkline:** `stroke-dashoffset` line draw (`spark-line`) + gentle vertical float (`float-slow`).
- **KPI cards:** Staggered entrance (`kpiRise`, 0/80/160/240ms) + smooth counter.
- **Status dot:** Pulsing ring (`livePulse`).
- **Uploader dropzone:** Glowing border on drag-over (`.drag-active`).
- **Toast notifications:** Slide-up feedback on validate, upload, remove, and download.
