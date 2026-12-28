"""
Simplify an STL mesh while preserving its overall shape.

Usage:
    python simplify_stl.py input.stl output.stl --target-faces 30000
"""

import argparse
from pathlib import Path

import trimesh


def load_mesh(path: Path) -> trimesh.Trimesh:
    mesh = trimesh.load(path, force="mesh")
    if isinstance(mesh, trimesh.Scene):
        mesh = trimesh.util.concatenate(list(mesh.geometry.values()))
    return mesh


def simplify_mesh(mesh: trimesh.Trimesh, target_faces: int) -> trimesh.Trimesh:
    if target_faces <= 0:
        raise ValueError("Target face count must be greater than zero.")

    if len(mesh.faces) <= target_faces:
        return mesh

    try:
        simplified = mesh.simplify_quadric_decimation(face_count=target_faces)
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "Mesh simplification requires the 'fast-simplification' package. "
            "Install it with: python -m pip install fast-simplification"
        ) from exc

    if simplified is None or simplified.is_empty:
        raise RuntimeError("Mesh simplification returned an empty mesh.")

    return simplified


def main() -> int:
    parser = argparse.ArgumentParser(description="Simplify an STL mesh.")
    parser.add_argument("input", type=Path, help="Input STL file")
    parser.add_argument("output", type=Path, help="Output STL file")
    parser.add_argument(
        "--target-faces",
        type=int,
        default=30000,
        help="Maximum number of output faces (default: 30000)",
    )
    args = parser.parse_args()

    if not args.input.is_file():
        print(f"Input not found: {args.input}")
        return 1

    args.output.parent.mkdir(parents=True, exist_ok=True)
    mesh = load_mesh(args.input)
    original_faces = len(mesh.faces)
    simplified = simplify_mesh(mesh, args.target_faces)
    simplified.export(args.output)

    print(f"Saved simplified mesh: {args.output}")
    print(f"Faces: {original_faces} -> {len(simplified.faces)}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (RuntimeError, ValueError) as exc:
        print(f"Error: {exc}")
        raise SystemExit(1)