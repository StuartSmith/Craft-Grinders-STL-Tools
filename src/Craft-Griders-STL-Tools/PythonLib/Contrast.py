import argparse

import trimesh
import numpy as np
from scipy.spatial import cKDTree


# ============================================================
# CONFIGURATION
# ============================================================

parser = argparse.ArgumentParser(description="Enhance local STL surface contrast/detail.")
parser.add_argument("input", nargs="?", default="input.stl", help="Input STL path")
parser.add_argument("output", nargs="?", default="enhanced_output.stl", help="Output STL path")
parser.add_argument("--stride", type=int, default=8, help="Analyze every Nth vertex (default: 8; use 1 for full resolution)")
args = parser.parse_args()

INPUT_FILE = args.input
OUTPUT_FILE = args.output


# ------------------------------------------------------------
# Target detail scale
#
# For a ~30 mm miniature:
#
# 0.08 = extremely fine
# 0.10 = very fine
# 0.12 = fine
# 0.15 = fine/medium
# 0.20 = medium
# ------------------------------------------------------------

DETAIL_RADIUS = 0.12


# ------------------------------------------------------------
# Amount of enhancement
# ------------------------------------------------------------

DETAIL_STRENGTH = 0.035


# ------------------------------------------------------------
# Absolute maximum vertex movement
# ------------------------------------------------------------

MAX_DISPLACEMENT = 0.05


# ------------------------------------------------------------
# Minimum detail strength
# ------------------------------------------------------------

DETAIL_THRESHOLD = 0.20


# ------------------------------------------------------------
# Mask smoothing
# ------------------------------------------------------------

SMOOTH_PASSES = 2


# ------------------------------------------------------------
# Automatically adapt DETAIL_RADIUS when the STL
# doesn't contain enough geometric resolution.
# ------------------------------------------------------------

AUTO_ADJUST_RADIUS = True


# ------------------------------------------------------------
# Minimum number of triangle-edge lengths that should
# fit inside the analysis radius.
#
# 2.0 means we want approximately two mesh edges
# across the detail scale.
# ------------------------------------------------------------

MIN_RESOLUTION_RATIO = 2.0


# ============================================================
# LOAD STL
# ============================================================

print()
print("Loading STL...")

mesh = trimesh.load(
    INPUT_FILE,
    force="mesh",
    process=False
)

if not isinstance(mesh, trimesh.Trimesh):
    raise RuntimeError(
        "Input file is not a valid triangular STL mesh."
    )

mesh.remove_unreferenced_vertices()

print(f"Vertices : {len(mesh.vertices):,}")
print(f"Faces    : {len(mesh.faces):,}")


# ============================================================
# MESH RESOLUTION ANALYSIS
# ============================================================

print()
print("Analyzing mesh resolution...")


# Get triangle edges
edges = mesh.edges_unique

edge_vectors = (
    mesh.vertices[edges[:, 0]]
    -
    mesh.vertices[edges[:, 1]]
)

edge_lengths = np.linalg.norm(
    edge_vectors,
    axis=1
)


# Remove zero-length edges
edge_lengths = edge_lengths[
    edge_lengths > 1e-9
]


median_edge = np.median(edge_lengths)
p10_edge = np.percentile(edge_lengths, 10)
p90_edge = np.percentile(edge_lengths, 90)
min_edge = np.min(edge_lengths)
max_edge = np.max(edge_lengths)


print()
print("Mesh resolution")
print("----------------")
print(f"Minimum edge : {min_edge:.4f} mm")
print(f"10% edge     : {p10_edge:.4f} mm")
print(f"Median edge  : {median_edge:.4f} mm")
print(f"90% edge     : {p90_edge:.4f} mm")
print(f"Maximum edge : {max_edge:.4f} mm")


# ============================================================
# CHECK WHETHER REQUESTED DETAIL SCALE IS REALISTIC
# ============================================================

requested_radius = DETAIL_RADIUS

required_radius = (
    median_edge
    * MIN_RESOLUTION_RATIO
)


if DETAIL_RADIUS < required_radius:

    if AUTO_ADJUST_RADIUS:

        DETAIL_RADIUS = required_radius

        print()
        print("WARNING:")
        print(
            f"Requested detail radius "
            f"{requested_radius:.3f} mm "
            f"is smaller than the mesh resolution."
        )

        print(
            f"Automatically adjusted analysis radius "
            f"to {DETAIL_RADIUS:.3f} mm."
        )

    else:

        print()
        print("WARNING:")
        print(
            "The STL does not have enough geometric "
            "resolution for the requested detail scale."
        )


# ============================================================
# FINAL RESOLUTION RATING
# ============================================================

resolution_ratio = (
    DETAIL_RADIUS / median_edge
)


print()
print(
    f"Detail radius : {DETAIL_RADIUS:.3f} mm"
)

print(
    f"Resolution ratio : {resolution_ratio:.2f}x"
)


if resolution_ratio < 1.5:

    print(
        "Resolution rating: POOR"
    )

elif resolution_ratio < 2.5:

    print(
        "Resolution rating: MARGINAL"
    )

elif resolution_ratio < 4.0:

    print(
        "Resolution rating: GOOD"
    )

else:

    print(
        "Resolution rating: VERY GOOD"
    )


# ============================================================
# NORMALS
# ============================================================

normals = mesh.vertex_normals


# ============================================================
# SPATIAL INDEX
# ============================================================

print()
print("Building spatial index...")

tree = cKDTree(
    mesh.vertices
)


# ============================================================
# SAMPLED LOCAL SURFACE ANALYSIS
# ============================================================

print()
print(f"Analyzing surface detail at {DETAIL_RADIUS:.3f} mm scale...")

if args.stride < 1:
    raise ValueError("--stride must be at least 1")

sample_indices = np.arange(0, len(mesh.vertices), args.stride, dtype=np.int64)
sampled_vertices = mesh.vertices[sample_indices]
sampled_normals = normals[sample_indices]
variation = np.zeros(len(mesh.vertices))
displacement = np.zeros(len(mesh.vertices))

for sample_position, (vertex, normal) in enumerate(zip(sampled_vertices, sampled_normals)):
    vertex_index = sample_indices[sample_position]
    nearby = np.asarray(tree.query_ball_point(vertex, DETAIL_RADIUS), dtype=np.int64)
    if len(nearby) < 3:
        continue

    vectors = mesh.vertices[nearby] - vertex
    distances = np.linalg.norm(vectors, axis=1)
    weights = np.exp(-(distances / DETAIL_RADIUS) ** 2)
    weight_sum = weights.sum()
    if weight_sum <= 1e-12:
        continue
    weights /= weight_sum

    normal_difference = 1.0 - np.clip(normals[nearby] @ normal, -1.0, 1.0)
    local_variation = np.sum(normal_difference * weights)
    variation[vertex_index] = local_variation

    valid = distances > 1e-6
    if np.any(valid):
        local_offset = np.sum((vectors[valid] @ normal) * weights[valid])
        displacement[vertex_index] = -local_offset

max_variation = variation[sample_indices].max()
if max_variation <= 1e-12:
    print("No significant surface detail detected.")
    mesh.export(OUTPUT_FILE, file_type="stl")
    raise SystemExit(0)

variation_normalized = variation / max_variation
detail_mask = np.clip(
    (variation_normalized - DETAIL_THRESHOLD) / (1.0 - DETAIL_THRESHOLD),
    0.0,
    1.0,
)
displacement *= detail_mask


# ============================================================
# SCALE ENHANCEMENT
# ============================================================

max_detected = np.max(
    np.abs(displacement)
)


if max_detected > 1e-12:

    displacement *= (
        DETAIL_STRENGTH /
        max_detected
    )


# ============================================================
# SAFETY LIMIT
# ============================================================

displacement = np.clip(
    displacement,
    -MAX_DISPLACEMENT,
    MAX_DISPLACEMENT
)


# ============================================================
# APPLY
# ============================================================

print(
    "Applying enhancement..."
)


mesh.vertices += (
    normals *
    displacement[:, None]
)


# ============================================================
# CLEAN
# ============================================================

print(
    "Cleaning mesh..."
)


mesh.remove_unreferenced_vertices()

mesh.process(
    validate=True
)


# ============================================================
# EXPORT
# ============================================================

print(
    "Saving STL..."
)


mesh.export(
    OUTPUT_FILE,
    file_type="stl"
)


# ============================================================
# RESULTS
# ============================================================

changed = (
    np.abs(displacement)
    > 0.001
)


print()
print(
    "=========================================="
)

print(
    "       STL DETAIL ENHANCEMENT COMPLETE"
)

print(
    "=========================================="
)

print()
print(
    f"Input STL        : {INPUT_FILE}"
)

print(
    f"Output STL       : {OUTPUT_FILE}"
)

print(
    f"Detail radius    : {DETAIL_RADIUS:.3f} mm"
)

print(
    f"Enhancement      : {DETAIL_STRENGTH:.3f} mm"
)

print(
    f"Max displacement : "
    f"{np.max(np.abs(displacement)):.3f} mm"
)

print(
    f"Changed vertices : "
    f"{np.count_nonzero(changed):,}"
)

print()