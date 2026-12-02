# Autonomous Space Debris Navigation & Removal Simulation (LEO)

A real-time 3D client-server simulation of an autonomous collector satellite navigating Low Earth Orbit (LEO) to locate, safely approach, and de-orbit space debris while avoiding collisions with active satellites and obstacles.

## Overview & Architecture

The system separates heavy geometric path-planning computations from real-time 3D visualization and physics using a **Python–Unity (C#) client-server architecture**:

* **Computation Server (Python):** Performs 3D spatial tessellation, graph construction, shortest-path routing, and trajectory smoothing.
* **Simulation Client (Unity / C#):** Runs an autonomous state machine controlling satellite kinematics, dynamic target acquisition, and impulse-based debris de-orbiting.

## Mathematical & Algorithmic Pipeline

1. **Spatial Tessellation (3D Voronoi Diagram):**
   Maps all orbital obstacles into a 3D Voronoi diagram. Because Voronoi edges and vertices remain equidistant from the nearest obstacles, the resulting network inherently maximizes collision-avoidance margins. Vertices too close to debris or intersecting Earth's radius ($R = 6,371\text{ km}$) are filtered out.
2. **Topological Graph Routing (Dijkstra's Algorithm):**
   Constructs an undirected graph over the filtered Voronoi network with 3D Euclidean edge weights and computes the shortest mathematically collision-free path from the collector to the target debris.
3. **Trajectory Smoothing (B-Spline Interpolation):**
   Converts piecewise-linear Voronoi paths (which contain sharp, non-differentiable corners) into smooth, continuous 3D trajectories suitable for realistic orbital motion.

## Unity Simulation & Kinematics (C#)

* **Autonomous State Machine:** Operates in a continuous mission loop—acquiring the next valid target, requesting a freshly computed Voronoi + B-Spline path from the server, executing interception, and moving to the next object without manual intervention.
* **Rotational Kinematics:** Uses Spherical Linear Interpolation (`Quaternion.Slerp`) to smoothly align the satellite's orientation along the curve.
* **Dynamic Target Filtering:** Scans and prioritizes debris strictly within the 500–1,000 km LEO altitude band using radial vector distances from Earth's center.
* **De-orbit Impulse Physics:** Upon interception, applies a directed impulse toward Earth's core (`Vector3.zero`), pushing debris down until it crosses the upper atmosphere burn-up threshold ($6,500\text{ km}$ from center).

## Tech Stack

* **Backend / Algorithms:** Python, SciPy, NetworkX, NumPy
* **3D Engine & Kinematics:** Unity, C#

## Future Directions

* Real-time iterative path recalculation for dynamically moving orbital obstacles and targets.
* Atmospheric decay modeling incorporating ballistic coefficients.
* Multi-target removal sequencing (e.g., TSP over Voronoi paths) to minimize total $\Delta v$ fuel expenditure.

## Authors

Ron Rud, Anna Kaidalov, and Polina Alekseev — Applied Geometry Project, B.Sc. in Applied Mathematics (HIT).
