import math
import re
import struct

LIMIT = 60 * 1024 * 1024
EDGES = 5200
CREASE = math.cos(math.radians(22))
PLA = 1.24


class ModelError(ValueError):
    pass


def read_stl(data: bytes) -> list:
    if len(data) >= 84:
        count = struct.unpack_from("<I", data, 80)[0]
        if count and len(data) >= 84 + count * 50 and abs(len(data) - (84 + count * 50)) < 512:
            return [tuple(values[i:i + 3] for i in (0, 3, 6))
                    for values in (struct.unpack_from("<9f", data, 84 + index * 50 + 12) for index in range(count))]
    points = [tuple(float(part) for part in match) for match in
              re.findall(r"vertex\s+(\S+)\s+(\S+)\s+(\S+)", data.decode("utf-8", "replace"))]
    return [tuple(points[i:i + 3]) for i in range(0, len(points) - 2, 3)]


def read_obj(data: bytes) -> list:
    points, triangles = [], []
    for line in data.decode("utf-8", "replace").splitlines():
        parts = line.split()
        if not parts:
            continue
        if parts[0] == "v" and len(parts) >= 4:
            points.append(tuple(float(part) for part in parts[1:4]))
        elif parts[0] == "f" and len(parts) >= 4:
            corners = []
            for part in parts[1:]:
                index = int(part.split("/")[0])
                corners.append(points[index - 1 if index > 0 else index])
            triangles += [(corners[0], corners[i], corners[i + 1]) for i in range(1, len(corners) - 1)]
    return triangles


def normal(a, b, c):
    u = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    v = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    length = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2)
    return (n[0] / length, n[1] / length, n[2] / length) if length > 1e-12 else None


def volume(triangles) -> float:
    total = 0.0
    for a, b, c in triangles:
        total += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6
    return abs(total)


def outline(triangles, scale: float) -> tuple:
    grid = max(scale * 1e-5, 1e-9)
    index, vertices, edges = {}, [], {}

    def place(point):
        slot = tuple(round(value / grid) for value in point)
        if slot not in index:
            index[slot] = len(vertices)
            vertices.append(point)
        return index[slot]

    for triangle in triangles:
        facing = normal(*triangle)
        if not facing:
            continue
        corners = [place(point) for point in triangle]
        for start, end in ((0, 1), (1, 2), (2, 0)):
            pair = tuple(sorted((corners[start], corners[end])))
            if pair[0] != pair[1]:
                edges.setdefault(pair, []).append(facing)
    ranked = []
    for pair, facings in edges.items():
        if len(facings) != 2:
            ranked.append((2.0, pair))
            continue
        bend = sum(x * y for x, y in zip(*facings))
        ranked.append((1.0 - bend, pair))
    sharp = [item for item in ranked if item[0] > 1.0 - CREASE]
    chosen = sharp if len(sharp) >= 60 else ranked
    chosen.sort(key=lambda item: -item[0])
    return vertices, [pair for _, pair in chosen[:EDGES]]


def build(name: str, data: bytes) -> dict:
    if len(data) > LIMIT:
        raise ModelError("Dosya çok büyük (en fazla 60 MB)")
    kind = name.lower().rsplit(".", 1)[-1]
    if kind not in ("stl", "obj"):
        raise ModelError("Yalnızca .stl ve .obj dosyaları açılabilir")
    try:
        triangles = read_stl(data) if kind == "stl" else read_obj(data)
    except (ValueError, IndexError, struct.error) as exc:
        raise ModelError(f"Model okunamadı: {exc}") from exc
    if not triangles or not all(math.isfinite(value) for triangle in triangles for point in triangle for value in point):
        raise ModelError("Dosyada geçerli bir üçgen bulunamadı")
    low = [min(point[axis] for triangle in triangles for point in triangle) for axis in range(3)]
    high = [max(point[axis] for triangle in triangles for point in triangle) for axis in range(3)]
    size = [high[axis] - low[axis] for axis in range(3)]
    span = max(size) or 1.0
    vertices, edges = outline(triangles, span)
    used = sorted({corner for pair in edges for corner in pair})
    moved = {old: new for new, old in enumerate(used)}
    middle = [(high[axis] + low[axis]) / 2 for axis in range(3)]
    points = [[round((vertices[old][0] - middle[0]) / span * 2, 4), round((vertices[old][2] - middle[2]) / span * 2, 4),
               round(-(vertices[old][1] - middle[1]) / span * 2, 4)] for old in used]
    solid = volume(triangles) / 1000
    return {
        "name": name, "points": points, "edges": [[moved[a], moved[b]] for a, b in edges],
        "size_mm": [round(value, 1) for value in size], "triangles": len(triangles), "volume_cm3": round(solid, 2),
        "grams_solid": round(solid * PLA, 1), "grams_estimate": round(solid * PLA * 0.4, 1),
    }
