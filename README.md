# Craft Grinders STL Tools

Craft Grinders STL Tools is a Windows desktop application built with WPF and .NET 8 for running common STL repair and machining-prep workflows.

The app uses a tree-based navigation panel to organize tools and a detail panel to host each workflow UI. It includes integrated Python scripts for geometry-processing tasks such as cutting magnet holes and repairing meshes until they are watertight.

## What This Project Provides

- A WPF tool host for STL-processing operations.
- User controls for task-focused workflows (for example: magnet hole cutting and watertight repair).
- A service layer for STL processing coordination.
- Embedded Python utilities under `PythonLib/` for mesh operations.

## Screen Workflows

### Cut Magnet Hole Screen

The **Cut Magnet Hole** screen is a drag-and-drop workflow for creating a cylindrical pocket in an STL.

![Cut Magnet Hole Screen](images/CutHole.png)

- You drop an `.stl` file into the input box.
- The app auto-generates an output file path ending in `.6.5.stl` in the same folder.
- Clicking **Cut Magnet Hole** runs the Python cutter with fixed parameters used by the app (`radius 3.25`, `height 2.5`, `axis z`, `position bottom`).
- If **Run water-tight repair after hole cut** is enabled (default), the app immediately runs the watertight repair pass on the cut result.

### Make Water Tight Screen

The **Make STL Water Tight** screen repairs a mesh to produce a watertight output suitable for downstream use.

![Make Water Tight Screen](images/WaterTight.png)

- You drop an `.stl` file into the input box.
- The app auto-generates an output file path ending in `.watertight.stl` in the same folder.
- Clicking **Make Water Tight** runs the repair pipeline, which attempts normal/inversion fixes, hole filling, cleanup, and fallback voxel-based reconstruction attempts.
- Status messages in the UI indicate progress and errors.

## Solution Layout

- `src/Craft-Griders-STL-Tools.sln`: Visual Studio solution.
- `src/Craft-Griders-STL-Tools/`: Main WPF application project.
- `src/Craft-Griders-STL-Tools/PythonLib/`: Python scripts and JSON configuration used by STL workflows.




