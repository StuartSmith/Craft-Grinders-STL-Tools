from __future__ import annotations

import argparse
from pathlib import Path
import traceback

import trimesh
from trimesh import repair


INPUT = Path("input.stl")
OUTPUT = Path("output-watertight.stl")


def cleanup_mesh(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    if hasattr(mesh, "unique_faces"):
        try:
            mesh.update_faces(mesh.unique_faces())
        except Exception:
            pass

    if hasattr(mesh, "nondegenerate_faces"):
        try:
            mesh.update_faces(mesh.nondegenerate_faces())
        except Exception:
            pass

    if hasattr(mesh, "remove_duplicate_faces"):
        try:
            mesh.remove_duplicate_faces()
        except Exception:
            pass

    if hasattr(mesh, "remove_degenerate_faces"):
        try:
            mesh.remove_degenerate_faces()
        except Exception:
            pass

    try:
        mesh.remove_unreferenced_vertices()
    except Exception:
        pass

    try:
        mesh.merge_vertices()
    except Exception:
        pass

    return mesh


def load_mesh(path: Path) -> trimesh.Trimesh:
    loaded = trimesh.load(path)
    if isinstance(loaded, trimesh.Scene):
        return trimesh.util.concatenate(list(loaded.geometry.values()))
    return loaded


def main() -> int:
    parser = argparse.ArgumentParser(description="Repair an STL mesh until it is watertight")
    parser.add_argument("input", nargs="?", default=str(INPUT), help="Input STL file")
    parser.add_argument("output", nargs="?", default=str(OUTPUT), help="Output STL file")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        print(f"Input not found: {input_path}")
        return 1

    output_path.parent.mkdir(parents=True, exist_ok=True)

    mesh = load_mesh(input_path)

    try:
        repair.fix_normals(mesh)
    except Exception:
        pass

    try:
        repair.fix_inversion(mesh)
    except Exception:
        pass

    try:
        repair.fill_holes(mesh)
    except Exception:
        pass

    cleanup_mesh(mesh)

    if mesh.is_watertight:
        mesh.export(output_path)
        print(f"Saved watertight mesh: {output_path}")
        return 0

    original_faces = max(len(mesh.faces), 1)
    try:
        components = mesh.split(only_watertight=True)
        if components:
            largest = max(components, key=lambda c: len(c.faces))
            cleanup_mesh(largest)
            face_ratio = len(largest.faces) / float(original_faces)
            if largest.is_watertight and face_ratio >= 0.60:
                largest.export(output_path)
                print(f"Saved watertight mesh (component): {output_path}")
                return 0
    except Exception:
        pass

    extent = max((mesh.bounds[1] - mesh.bounds[0]).max(), 1e-6)
    divisors = [220.0, 280.0, 340.0, 420.0, 520.0, 640.0]

    for i, divisor in enumerate(divisors, start=1):
        pitch = extent / divisor
        try:
            vox = mesh.voxelized(pitch)
            vox = vox.fill()
            candidate = vox.marching_cubes
            cleanup_mesh(candidate)

            if candidate.is_watertight:
                candidate.export(output_path)
                print(f"Saved watertight mesh (voxel attempt {i}): {output_path}")
                return 0
        except Exception as exc:
            print(f"Voxel attempt {i} failed: {exc}")

    print("Failed to produce a watertight mesh with available automated methods.")
    return 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        raise SystemExit(3)
