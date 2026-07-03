"""
STL Cylinder Cutter
Cuts a cylindrical hole through the center of an STL mesh.

Usage:
    python cylinder_cut.py                           # Uses config.json in script directory
    python cylinder_cut.py --config myconfig.json    # Uses specified config file
    python cylinder_cut.py input.stl output.stl --radius 5 --height 50 --axis z
"""

import argparse
import json
import os
import numpy as np
import trimesh


def create_cylinder(radius: float, height: float, axis: str = 'z', sections: int = 64) -> trimesh.Trimesh:
    """
    Create a cylinder mesh centered at the origin.

    Args:
        radius: Radius of the cylinder
        height: Height of the cylinder
        axis: Axis along which the cylinder is oriented ('x', 'y', or 'z')
        sections: Number of sections for cylinder smoothness

    Returns:
        trimesh.Trimesh: Cylinder mesh
    """
    cylinder = trimesh.creation.cylinder(radius=radius, height=height, sections=sections)

    if axis.lower() == 'x':
        rotation = trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0])
        cylinder.apply_transform(rotation)
    elif axis.lower() == 'y':
        rotation = trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0])
        cylinder.apply_transform(rotation)

    return cylinder


def cut_cylinder_from_mesh(
    mesh: trimesh.Trimesh,
    radius: float,
    height: float = None,
    axis: str = 'z',
    center: np.ndarray = None,
    position: str = 'center',
    sections: int = 64
) -> trimesh.Trimesh:
    """
    Cut a cylindrical hole from a mesh.
    """
    bounds = mesh.bounds
    mesh_extent = bounds[1] - bounds[0]

    if height is None:
        height = np.max(mesh_extent) * 1.5

    if center is None:
        center = mesh.centroid.copy()
        axis_idx = {'x': 0, 'y': 1, 'z': 2}[axis.lower()]

        if position == 'bottom':
            center[axis_idx] = bounds[0][axis_idx] + height / 2
        elif position == 'top':
            center[axis_idx] = bounds[1][axis_idx] - height / 2

    cylinder = create_cylinder(radius, height, axis, sections)
    cylinder.apply_translation(center)

    try:
        result = mesh.difference(cylinder, engine='blender')
    except Exception:
        try:
            result = mesh.difference(cylinder, engine='manifold')
        except Exception:
            result = mesh.difference(cylinder)

    return result


def get_script_directory() -> str:
    return os.path.dirname(os.path.abspath(__file__))


def load_config(config_path: str = None) -> dict:
    if config_path is None:
        config_path = os.path.join(get_script_directory(), 'cylinder_cut.json')

    if os.path.exists(config_path):
        with open(config_path, 'r') as f:
            return json.load(f)

    return {}


def main():
    parser = argparse.ArgumentParser(
        description='Cut a cylindrical hole through the center of an STL mesh.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument('input', nargs='?', default=None, help='Input STL file path')
    parser.add_argument('output', nargs='?', default=None, help='Output STL file path')
    parser.add_argument('--config', type=str, default=None,
                        help='Path to JSON config file (default: cylinder_cut.json in script directory)')
    parser.add_argument('--radius', '-r', type=float, default=None,
                        help='Radius of the cylinder to cut')
    parser.add_argument('--height', '-H', type=float, default=None,
                        help='Height of the cylinder (default: auto-sized to mesh)')
    parser.add_argument('--axis', '-a', choices=['x', 'y', 'z'], default=None,
                        help='Axis along which to cut the cylinder (default: z)')
    parser.add_argument('--center', '-c', type=float, nargs=3, default=None,
                        metavar=('X', 'Y', 'Z'),
                        help='Center point for the cylinder (overrides --position)')
    parser.add_argument('--position', '-p', choices=['center', 'bottom', 'top'], default=None,
                        help='Position cylinder at center, bottom, or top of mesh along axis (default: center)')
    parser.add_argument('--sections', '-s', type=int, default=None,
                        help='Number of sections for cylinder smoothness (default: 64)')
    parser.add_argument('--ascii', action='store_true',
                        help='Save as ASCII STL instead of binary')

    args = parser.parse_args()

    config = load_config(args.config)

    input_file = args.input if args.input is not None else config.get('input')
    output_file = args.output if args.output is not None else config.get('output')
    radius = args.radius if args.radius is not None else config.get('radius')
    height = args.height if args.height is not None else config.get('height')
    axis = args.axis or config.get('axis', 'z')
    position = args.position or config.get('position', 'center')
    sections = args.sections if args.sections is not None else config.get('sections', 64)
    use_ascii = args.ascii or config.get('ascii', False)

    center = args.center
    if center is None and 'center' in config and config['center'] is not None:
        center = config['center']

    if not input_file:
        print("Error: Input file required. Provide via command line or cylinder_cut.json")
        return 1
    if not output_file:
        print("Error: Output file required. Provide via command line or cylinder_cut.json")
        return 1
    if radius is None:
        print("Error: Radius required. Provide via --radius or cylinder_cut.json")
        return 1

    script_dir = get_script_directory()
    if not os.path.isabs(input_file):
        input_file = os.path.join(script_dir, input_file)
    if not os.path.isabs(output_file):
        output_file = os.path.join(script_dir, output_file)

    print(f"Loading mesh from: {input_file}")
    mesh = trimesh.load(input_file)

    if isinstance(mesh, trimesh.Scene):
        mesh = trimesh.util.concatenate(list(mesh.geometry.values()))

    if center is not None and not isinstance(center, np.ndarray):
        center = np.array(center)

    result = cut_cylinder_from_mesh(
        mesh=mesh,
        radius=radius,
        height=height,
        axis=axis,
        center=center,
        position=position,
        sections=sections
    )

    if result is None or len(result.vertices) == 0:
        print("Error: Boolean operation failed - result is empty")
        return 1

    file_type = 'stl_ascii' if use_ascii else 'stl'
    result.export(output_file, file_type=file_type)
    print(f"Saved to: {output_file}")

    return 0


if __name__ == '__main__':
    exit(main())
