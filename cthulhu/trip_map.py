"""Offline campus illustration. Only the middle of a trip uses the path graph.

Keep the two unmatched ends separate. A dot on the venue perimeter establishes
neither an entrance nor a way through an unmapped plaza.
"""

from functools import lru_cache
from math import dist

from .storage import DATA, read
from .egress import KEY
from .walk_graph import network, shortest_walk

LANDMARKS = read(DATA / "landmarks.json")


def project(point, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    dot = (point[0] - a[0]) * dx + (point[1] - a[1]) * dy
    t = max(0, min(1, dot / max(dx * dx + dy * dy, 1e-9)))
    return [round(a[0] + t * dx, 2), round(a[1] + t * dy, 2)]


def path_preview(gate, target):
    campus, _ = network()
    nodes = campus["nodes"]
    origin, building = LANDMARKS[gate]["xy"], LANDMARKS[target]

    # Use the closest point on the path itself, even along a long segment.
    # Try either direction from that point. Never connect two disconnected paths.
    def snap(edge):
        return project(origin, nodes[edge[0]], nodes[edge[1]])

    edge = min(campus["edges"], key=lambda e: dist(origin, snap(e)))
    start = snap(edge)
    end = min(range(len(nodes)), key=lambda n: dist(nodes[n], building["xy"]))
    options = []
    for node in edge:
        result = shortest_walk(node, end)
        if result:
            points = result["points"]
            if start != points[0]:
                points.insert(0, start)
            options.append(points)
    if not options:
        return None
    points = min(options, key=lambda path: sum(map(dist, path, path[1:])))
    # Use a point on the footprint, never draw a suggested walk into the building.
    poly = building["polygon"]
    rim = min(
        (project(points[-1], a, b) for a, b in zip(poly, poly[1:])),
        key=lambda p: dist(points[-1], p),
    )
    return dict(
        destination=target,
        points=points,
        rim=rim,
        startGap=round(dist(origin, start)),
        endGap=round(dist(points[-1], rim)),
    )


@lru_cache(maxsize=1)
def campus_paths():
    """Compute the six public map pairs once. The drill filters these at display time."""
    paths = {}
    for gates, buildings in KEY.values():
        mapped = [name for name in buildings if name in LANDMARKS]
        if len(mapped) == 1:
            for gate in gates:
                example = path_preview(gate, mapped[0])
                if example:
                    paths[gate] = example
    return paths
