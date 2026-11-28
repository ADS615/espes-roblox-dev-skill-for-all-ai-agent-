# BUILD PLAN — Ironband Crate
**Asset class:** prop-small (budget 1,000 tris) | **Collision:** box | **Pivot:** ground center (stackable)
**Silhouette sentence:** a stout iron-banded supply crate, wider than it is tall, with a recessed lid seam and a stencil on the front face
**Reference donor:** none — original design per brief ("rugged tycoon dropper feed crate"); palette pulled from island wood tones
**Palette (vertex colors):** body `#8a5a2b`, lid `#9b6a34`, band `#3c3f45`, stencil `#d8c9a3`

## Parts (build list — execute in order)
| # | Part | Op | Dims (studs) | Position (studs) | Material | Tris |
|---|------|----|--------------|------------------|----------|------|
| 1 | body | cube | 3.2 × 2.2 × 3.2 | (0, 1.10, 0) | wood VC | 12 |
| 2 | lid | cube | 3.3 × 0.28 × 3.3 | (0, 2.34, 0) | wood VC lighter | 12 |
| 3 | bands ×4 | cube (scaled) | 3.34 × 0.34 × 0.30 | x=±1.60 faces & z=±1.60 faces, y=1.10 | iron PBR-ish | 48 |
| 4 | bolts ×8 | cylinder 6-side | r=0.12, h=0.10 | band corners, protrude 0.05 | iron | 96 |
| 5 | stencil | plane | 1.4 × 0.7 | front face, z=1.61, y=1.25 | paint VC | 2 |
| 6 | lid seam | boolean groove | n/a — 0.02 stud inset visual line | y=2.20 | — | +60 |
**Total ≈ 230 tris** — 23% of budget. Good: headroom for a `solidify` rim if the silhouette reads thin.

## Rules for this build
- Lid/body seam offset: 0.02 studs — never coplanar faces (Z-fighting)
- Bolts must protrude, never z-fight with bands
- No N-gons; triangulate on export
- Vertex colors bake at export (`--embed-colors`); no texture memory cost

## Verification trail
- [ ] three.js sketch approved (qa/crate_previs_*.png)
- [ ] Mini Blender render parity vs sketch ≥ 0.90
- [ ] Collision box dims 3.3 × 2.6 × 3.3 within 15% of visual bounds
- [ ] Manifest QA block filled
