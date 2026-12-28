"""
Join a body mesh and an optional accessory mesh (e.g. a knight and its sword)
into a single connected solid, then Loop-subdivide the result so curved
surfaces (e.g. faceted armor/round edges) get enough polygons for a slicer
to render them as round instead of flat-faceted.

If the body mesh already contains everything it needs (e.g. a sword modeled
as part of the same file), omit the accessory to just refine it in place.

Usage:
    python join_and_refine.py body.stl output.stl --subdivide 1
    python join_and_refine.py body.stl output.stl --accessory accessory.stl --subdivide 1
    python join_and_refine.py body.stl output.stl --union-all --subdivide 1
"""

from __future__ import annotations

import argparse
from pathlib import Path

import trimesh
from trimesh import repair


def load_mesh(path: Path) -> trimesh.Trimesh:
    mesh = trimesh.load(path, force="mesh")
    if isinstance(mesh, trimesh.Scene):
        mesh = trimesh.util.concatenate(list(mesh.geometry.values()))
    return mesh


def _union(a: trimesh.Trimesh, b: trimesh.Trimesh) -> trimesh.Trimesh | None:
    for engine in ("manifold", "blender"):
        try:
            result = trimesh.boolean.union([a, b], engine=engine)
            if result is not None and len(result.faces) > 0:
                return result
        except Exception:
            continue
    return None


def join_meshes(body: trimesh.Trimesh, accessory: trimesh.Trimesh) -> tuple[trimesh.Trimesh, bool]:
    """Fuse two overlapping/touching meshes into one solid.

    Returns (mesh, fused) where fused indicates a true boolean union happened.
    If the parts don't overlap or no boolean engine is available, they are
    concatenated and touching vertices are welded so they form one connected
    mesh instead of two separate floating solids.
    """
    overlap = not (
        (body.bounds[1] < accessory.bounds[0]).any()
        or (accessory.bounds[1] < body.bounds[0]).any()
    )

    if overlap:
        fused = _union(body, accessory)
        if fused is not None:
            return fused, True

    combined = trimesh.util.concatenate([body, accessory])
    combined.merge_vertices()
    return combined, False


# Fragments smaller than this after a boolean union are numerical noise from
# the boolean engine (sliver faces at seams), not real geometry.
MIN_SLIVER_FACES = 200
MIN_SLIVER_EXTENT = 1.0


def union_all_parts(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    """Collapse every disconnected/overlapping/nested part of a mesh down to
    just its outer boundary. Any hidden internal duplicate geometry (e.g. a
    smaller ring nested inside a larger one) is discarded automatically
    because a boolean union only keeps the true exterior surface."""
    parts = mesh.split(only_watertight=False)
    if len(parts) <= 1:
        return mesh

    unioned = None
    for engine in ("manifold", "blender"):
        try:
            unioned = trimesh.boolean.union(parts, engine=engine)
            if unioned is not None and len(unioned.faces) > 0:
                break
        except Exception:
            unioned = None

    if unioned is None:
        return mesh

    result_parts = unioned.split(only_watertight=False)
    kept = [
        p
        for p in result_parts
        if len(p.faces) >= MIN_SLIVER_FACES and max(p.bounds[1] - p.bounds[0]) > MIN_SLIVER_EXTENT
    ]
    if not kept:
        return unioned

    return trimesh.util.concatenate(kept) if len(kept) > 1 else kept[0]


def refine(mesh: trimesh.Trimesh, iterations: int) -> trimesh.Trimesh:
    """Loop-subdivide the mesh: adds polygons and pulls low-poly curved
    surfaces toward their smooth limit shape, restoring rounded detail."""
    vertices, faces = trimesh.remesh.subdivide_loop(mesh.vertices, mesh.faces, iterations=iterations)
    refined = trimesh.Trimesh(vertices=vertices, faces=faces)
    try:
        repair.fix_normals(refined)
    except Exception:
        pass
    return refined


def main() -> int:
    parser = argparse.ArgumentParser(description="Join STL parts (optional) and refine curved surfaces.")
    parser.add_argument("body", type=Path, help="Body STL file (e.g. the knight)")
    parser.add_argument("output", type=Path, help="Output STL file")
    parser.add_argument(
        "--accessory",
        type=Path,
        default=None,
        help="Optional accessory STL file (e.g. a separate sword) to join onto the body",
    )
    parser.add_argument(
        "--subdivide",
        type=int,
        default=1,
        help="Number of Loop-subdivision passes to add polygons and smooth curves (default: 1)",
    )
    parser.add_argument(
        "--union-all",
        action="store_true",
        help="Boolean-union every disconnected part together, keeping only the outer shell "
        "(discards hidden/duplicate/nested internal geometry)",
    )
    args = parser.parse_args()

    if not args.body.is_file():
        print(f"Body input not found: {args.body}")
        return 1
    if args.accessory is not None and not args.accessory.is_file():
        print(f"Accessory input not found: {args.accessory}")
        return 1

    args.output.parent.mkdir(parents=True, exist_ok=True)

    body = load_mesh(args.body)

    if args.accessory is not None:
        accessory = load_mesh(args.accessory)
        joined, fused = join_meshes(body, accessory)
        status = "fused" if fused else "connected"
    else:
        joined = body
        status = "refined (no accessory joined)"

    if args.union_all:
        joined = union_all_parts(joined)
        status += ", unioned to outer shell"

    if args.subdivide > 0:
        joined = refine(joined, args.subdivide)

    joined.export(args.output)

    print(f"Saved {status} mesh: {args.output}")
    print(f"Faces: {len(joined.faces)}, watertight: {joined.is_watertight}")
    return 0 if joined.is_watertight else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception as exc:
        print(f"Error: {exc}")
        raise SystemExit(3)
