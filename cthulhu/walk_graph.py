"""Walking distances on the bundled OpenStreetMap campus pedestrian network."""

from functools import lru_cache
from heapq import heappop, heappush
from math import dist, ceil


from .storage import DATA, read


RADIUS = 32


@lru_cache(maxsize=1)
def network():
    campus = read(DATA / "campus.json")
    points = campus["nodes"]
    neighbors = [[] for _ in points]
    for a, b in campus["edges"]:
        weight = dist(points[a], points[b])
        neighbors[a].append((b, weight))
        neighbors[b].append((a, weight))
    return campus, neighbors


def intersects(a, b, center):
    x, y = center
    dx, dy = b[0] - a[0], b[1] - a[1]
    dot = (x - a[0]) * dx + (y - a[1]) * dy
    t = min(1, max(0, dot / max(dx * dx + dy * dy, 0.00001)))
    return (a[0] + t * dx - x) ** 2 + (a[1] + t * dy - y) ** 2 <= RADIUS**2


def shortest_walk(start, end, zones=()):
    """Route between two existing pedestrian nodes, without adding off-network edges."""
    campus, neighbors = network()
    coords = campus["nodes"]
    distances = {start: 0}
    parent = {start: None}
    queue = [(0, start)]
    while queue:
        length, a = heappop(queue)
        if length > distances[a]:
            continue
        if a == end:
            points = []
            while a is not None:
                points.append(coords[a])
                a = parent[a]
            return dict(points=points[::-1], meters=round(length), minutes=ceil(length / 80))
        for b, cost in neighbors[a]:
            new = length + cost
            if new >= distances.get(b, float("inf")):
                continue
            if any(intersects(coords[a], coords[b], center) for center in zones):
                continue
            distances[b], parent[b] = new, a
            heappush(queue, (new, b))
    return None
