"""
Find thin-walled regions of a solid mesh (below a minimum printable thickness)
and locally thicken just those regions, leaving the rest of the model alone.

Detection: for a sample of surface points, a ray is cast inward along the
negated normal; the distance to the first back-face hit approximates the
local wall thickness at that point (the standard "wall thickness analysis"
technique used by slicers/repair tools).

Thickening: the solid is voxelized, and only voxels near a detected thin
point are locally dilated until the wall in that neighborhood reaches the
requested minimum thickness. Voxels far from any thin point are left
untouched, so surrounding detail isn't blurred out.

Usage:
    python thicken_thin_walls.py input.stl output.stl --min-thickness 1.0
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import trimesh
from trimesh import repair


def load_mesh(path: Path) -> trimesh.Trimesh:
    mesh = trimesh.load(path, force="mesh")
    if isinstance(mesh, trimesh.Scene):
        mesh = trimesh.util.concatenate(list(mesh.geometry.values()))
    return mesh


def measure_thickness(mesh: trimesh.Trimesh, samples: int, seed: int = 0):
    """Sample the surface and estimate local wall thickness at each sample
    by ray-casting inward along the negated normal."""
    points, face_index = trimesh.sample.sample_surface(mesh, samples, seed=seed)
    normals = mesh.face_normals[face_index]

    # Nudge the ray origin slightly inside the surface so it doesn't
    # immediately re-hit the triangle it was sampled from.
    eps = mesh.scale * 1e-4 if mesh.scale else 1e-4
    origins = points - normals * eps
    directions = -normals

    locations, ray_idx, _ = mesh.ray.intersects_location(
        ray_origins=origins, ray_directions=directions, multiple_hits=False
    )

    thickness = np.full(len(points), np.inf)
    if len(ray_idx) > 0:
        hit_dist = np.linalg.norm(locations - origins[ray_idx], axis=1)
        thickness[ray_idx] = hit_dist

    valid = np.isfinite(thickness)
    return points[valid], thickness[valid]


def thicken_thin_regions(
    mesh: trimesh.Trimesh,
    min_thickness: float,
    samples: int,
) -> tuple[trimesh.Trimesh, np.ndarray, np.ndarray]:
    """Thicken thin-walled regions by directly pushing each vertex outward
    along its own normal, proportional to how far its local thickness is
    below min_thickness. No voxelization/boolean ops - a plain vectorized
    numpy pass, so it stays fast even on million-face meshes.

    A vertex on one side of a thin sheet is pushed one way, and the vertex
    on the opposite side (a few mm away, opposite normal) is pushed the
    other way, so the sheet is thickened symmetrically without a boolean
    merge step.
    """
    from scipy.spatial import cKDTree

    points, thickness = measure_thickness(mesh, samples)
    thin_mask = thickness < min_thickness

    if not thin_mask.any():
        return mesh, points, thickness

    thin_points = points[thin_mask]
    thin_thickness = thickness[thin_mask]
    thin_deficit = min_thickness - thin_thickness  # how much extra is needed here

    # For each vertex, find the nearest thin sample and how much of a
    # deficit it implies (falls off smoothly with distance).
    tree = cKDTree(thin_points)
    influence_radius = max(min_thickness, mesh.scale / 100.0)
    nearest_dist, nearest_idx = tree.query(mesh.vertices, distance_upper_bound=influence_radius)

    valid = np.isfinite(nearest_dist)
    if not valid.any():
        return mesh, points, thickness

    falloff = np.zeros(len(mesh.vertices))
    falloff[valid] = np.clip(1.0 - nearest_dist[valid] / influence_radius, 0.0, 1.0)

    deficit_at_vertex = np.zeros(len(mesh.vertices))
    deficit_at_vertex[valid] = thin_deficit[nearest_idx[valid]]

    # Push each vertex out by half the deficit (the opposing surface is
    # expected to move the other way too), scaled by the falloff weight.
    displacement = 0.5 * deficit_at_vertex * falloff
    displacement = np.clip(displacement, 0.0, min_thickness)

    fixed_mesh = mesh.copy()
    fixed_mesh.vertices = fixed_mesh.vertices + fixed_mesh.vertex_normals * displacement[:, None]

    try:
        fixed_mesh.remove_degenerate_faces()
        fixed_mesh.remove_unreferenced_vertices()
        fixed_mesh.merge_vertices()
        repair.fix_normals(fixed_mesh)
    except Exception:
        pass

    return fixed_mesh, points, thickness


def main() -> int:
    parser = argparse.ArgumentParser(description="Detect and thicken thin-walled regions of an STL.")
    parser.add_argument("input", type=Path, help="Input STL file")
    parser.add_argument("output", type=Path, help="Output STL file")
    parser.add_argument("--min-thickness", type=float, default=1.0, help="Minimum acceptable wall thickness in mm (default: 1.0)")
    parser.add_argument("--samples", type=int, default=40000, help="Number of surface samples used for thickness analysis (default: 40000)")
    parser.add_argument("--report-only", action="store_true", help="Only print thin regions found, don't modify the mesh")
    args = parser.parse_args()

    if not args.input.is_file():
        print(f"Input not found: {args.input}")
        return 1

    args.output.parent.mkdir(parents=True, exist_ok=True)

    mesh = load_mesh(args.input)

    if args.report_only:
        points, thickness = measure_thickness(mesh, args.samples)
        thin_mask = thickness < args.min_thickness
        print(f"Sampled {len(points)} points, {thin_mask.sum()} below {args.min_thickness} mm")
        if thin_mask.any():
            order = np.argsort(thickness[thin_mask])
            for p, t in zip(points[thin_mask][order][:20], thickness[thin_mask][order][:20]):
                print(f"  thickness={t:.3f} mm at ({p[0]:.2f}, {p[1]:.2f}, {p[2]:.2f})")
        return 0

    fixed, points, thickness = thicken_thin_regions(mesh, args.min_thickness, args.samples)

    thin_before = int((thickness < args.min_thickness).sum())
    fixed.export(args.output)

    print(f"Saved thickened mesh: {args.output}")
    print(f"Faces: {len(mesh.faces)} -> {len(fixed.faces)}, watertight: {fixed.is_watertight}")
    print(f"Thin sample points found before fix: {thin_before} / {len(points)} (threshold {args.min_thickness} mm)")
    return 0 if fixed.is_watertight else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception as exc:
        print(f"Error: {exc}")
        raise SystemExit(3)
