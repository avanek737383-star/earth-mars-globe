#!/usr/bin/env python3
"""Static checks for the Earth & Mars Globe page and vendored Earth data."""
import json, os, re, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
html = open(os.path.join(ROOT, "public", "index.html")).read()
fails = []

def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)

# Removed controls stay removed (Andrew, Dec 14 2026 evening)
for gone in ("Pause spin", "Auto tiles", "Viking color</button>",
             "MOLA relief</button>", "CTX 5 m</button>", "Landing sites",
             "Open full", "layerRow", "spinBtn", "siteRow"):
    check(f"removed: {gone}", gone not in html)

# Header row order: Mars left, Earth center, zoom right
check("header order Mars<Earth<zoom",
      html.index('id="marsBtn"') < html.index('id="earthBtn"') < html.index('id="zoomIn"'))
check("header grid 1fr auto 1fr", "grid-template-columns:1fr auto 1fr" in html)

# Dragging must not select/highlight text
check("user-select none", "user-select:none" in html)
check("touch-action none", "touch-action:none" in html)

# Spin stops when interaction starts; starts zoomed out beneath the header
check("spin stops on pointerdown",
      bool(re.search(r"pointerdown.*?spinning=false", html, re.S)))
check("fit-to-viewport start", "fitDistance" in html and "baseOffsetY" in html)

# Big yellow landing dots
check("big marker dot", "SphereGeometry(.040" in html)

# Earth zoom tiers, in order, reversible by the same thresholds
for token in ("./data/'+n+'.geojson", "get('countries')", "get('states')", "get('cities')",
              "earthTier", "fade(z,3.9,3.35)", "fade(z,2.55,2.05)", "fade(z,1.9,1.55)"):
    check(f"earth tier token {token}", token in html)

# Vendored data is valid GeoJSON with the expected coverage
expect = {"countries": 200, "states": 3000, "cities": 2500}
for name, minimum in expect.items():
    path = os.path.join(ROOT, "public", "data", name + ".geojson")
    doc = json.load(open(path))
    check(f"{name}.geojson >= {minimum} features", len(doc["features"]) >= minimum)
    check(f"{name} source noted", "Natural Earth" in doc.get("source", ""))
states = json.load(open(os.path.join(ROOT, "public", "data", "states.geojson")))
check("Michigan present", any(f["properties"]["n"] == "Michigan" for f in states["features"]))
cities = json.load(open(os.path.join(ROOT, "public", "data", "cities.geojson")))
check("Grand Rapids present", any(f["properties"]["n"] == "Grand Rapids" for f in cities["features"]))

# Version trackers agree
version = open(os.path.join(ROOT, "VERSION")).read().strip()
tracker = json.load(open(os.path.join(ROOT, "public", "version.json")))
check("VERSION matches version.json", tracker["version"] == version)

sys.exit(1 if fails else 0)
