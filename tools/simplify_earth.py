#!/usr/bin/env python3
"""Simplify Natural Earth (public domain) GeoJSON for the Earth & Mars Globe.

Source: nvkelso/natural-earth-vector GeoJSON exports of Natural Earth data.
Natural Earth is public domain (naturalearthdata.com/about/terms-of-use).
Outputs compact vendored GeoJSON: exterior rings only, Douglas-Peucker
simplified, coordinates rounded, minimal properties:
  n=name, a=admin/country, x/y=label lon/lat, r=label rank, p=population, s=sqrt(bbox area) deg,
  c=1 for a capital city.
"""
import json, math, os, sys

SRC = os.environ.get("NE_SRC", os.path.expanduser("~/globe-data-src-20261214"))
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "public", "data")

def dp(points, tol):
    """Douglas-Peucker on [(x,y),...]; returns kept points."""
    if len(points) <= 2:
        return points
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        a, b = stack.pop()
        ax, ay = points[a]; bx, by = points[b]
        dx, dy = bx - ax, by - ay
        norm = math.hypot(dx, dy)
        worst, wi = tol, -1
        for i in range(a + 1, b):
            px, py = points[i]
            if norm == 0:
                d = math.hypot(px - ax, py - ay)
            else:
                d = abs(dy * px - dx * py + bx * ay - by * ax) / norm
            if d > worst:
                worst, wi = d, i
        if wi >= 0:
            keep[wi] = True
            stack.append((a, wi)); stack.append((wi, b))
    return [p for p, k in zip(points, keep) if k]

def simplify_ring(ring, tol):
    pts = [(float(x), float(y)) for x, y in ring]
    # drop closing duplicate for DP, re-close after
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts = pts[:-1]
    if len(pts) < 3:
        return None
    kept = dp(pts + [pts[0]], tol)
    out = []
    for x, y in kept:
        p = [round(x, 2), round(y, 2)]
        if not out or out[-1] != p:
            out.append(p)
    if len(out) < 4:
        return None
    if out[0] != out[-1]:
        out.append(out[0])
    return out

def bbox_size(geom):
    best=0
    src=[geom["coordinates"]] if geom["type"]=="Polygon" else geom["coordinates"]
    for poly in src:
        xs=[c[0] for c in poly[0]]; ys=[c[1] for c in poly[0]]
        best=max(best, min(max(xs)-min(xs),180)*(max(ys)-min(ys)))
    return round(best**0.5,1)

def polygons(geom, tol):
    polys = []
    src = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
    for poly in src:
        ring = simplify_ring(poly[0], tol)  # exterior ring only
        if ring:
            polys.append([ring])
    if not polys:
        return None
    if len(polys) == 1:
        return {"type": "Polygon", "coordinates": polys[0]}
    return {"type": "MultiPolygon", "coordinates": polys}

def load(name):
    with open(os.path.join(SRC, name)) as f:
        return json.load(f)["features"]

def write(name, features, note):
    os.makedirs(OUT, exist_ok=True)
    doc = {"type": "FeatureCollection",
           "source": "Natural Earth (public domain), simplified for Earth & Mars Globe. " + note,
           "features": features}
    path = os.path.join(OUT, name)
    with open(path, "w") as f:
        json.dump(doc, f, separators=(",", ":"), ensure_ascii=False)
    print(name, len(features), "features", os.path.getsize(path), "bytes")

# Countries (1:50m)
feats = []
for f in load("ne_50m_admin_0_countries.geojson"):
    p, g = f["properties"], polygons(f["geometry"], 0.04)
    if not g:
        continue
    feats.append({"type": "Feature",
                  "properties": {"n": {"United States of America": "United States"}.get(p.get("NAME"), p.get("NAME") or p.get("ADMIN")),
                                 "x": round(p["LABEL_X"], 2), "y": round(p["LABEL_Y"], 2),
                                 "r": p.get("LABELRANK") or 9,
                                 "p": int(p.get("POP_EST") or 0), "s": bbox_size(f["geometry"])},
                  "geometry": g})
write("countries.geojson", feats, "ne_50m_admin_0_countries, exterior rings, DP tol 0.04 deg.")

# States / provinces (1:10m for worldwide coverage, simplified harder)
feats = []
for f in load("ne_10m_admin_1_states_provinces.geojson"):
    p, g = f["properties"], polygons(f["geometry"], 0.08)
    if not g or not p.get("name"):
        continue
    feats.append({"type": "Feature",
                  "properties": {"n": p["name"], "a": p.get("admin") or "",
                                 "x": round(float(p.get("longitude") or 0), 2),
                                 "y": round(float(p.get("latitude") or 0), 2),
                                 "r": p.get("labelrank") or 9, "s": bbox_size(f["geometry"])},
                  "geometry": g})
write("states.geojson", feats, "ne_10m_admin_1_states_provinces, exterior rings, DP tol 0.08 deg.")

# Cities: 100k+ population, plus national capitals of any size
feats = []
for f in load("ne_10m_populated_places_simple.geojson"):
    p = f["properties"]
    pop = int(p.get("pop_max") or 0)
    capital = str(p.get("featurecla") or "").startswith("Admin-0 capital")
    if pop < 100000 and not capital:
        continue
    lon, lat = f["geometry"]["coordinates"][:2]
    feats.append({"type": "Feature",
                  "properties": {"n": p["name"], "a": p.get("adm0name") or "",
                                 "p": pop, "c": 1 if capital else 0},
                  "geometry": {"type": "Point",
                               "coordinates": [round(float(lon), 3), round(float(lat), 3)]}})
feats.sort(key=lambda f: -f["properties"]["p"])
write("cities.geojson", feats, "ne_10m_populated_places_simple, pop>=100k or national capital.")
