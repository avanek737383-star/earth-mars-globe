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

# Floating switcher order: Mars, Earth, then zoom below (Dec 15 2026)
check("switcher order Mars<Earth<zoom",
      html.index('id="marsBtn"') < html.index('id="earthBtn"') < html.index('id="zoomIn"'))
# Switcher floats top-left on the launcher Awake/✕ level (safe+10, 52px),
# compact enough to stay clear of that top-right strip; no header bar.
check("switcher on Awake row level",
      "top:calc(env(safe-area-inset-top,0px) + 10px)" in html
      and "height:52px" in html and "max-width:calc(100vw - 242px)" in html)
check("no full-width header bar", "grid-template-columns:1fr auto 1fr" not in html)
check("viewport-fit cover for safe-area", "viewport-fit=cover" in html)

# flyTo sign regression (Dec 15 2026): targetRot.y must be atan2(-v.x, v.z).
# atan2(v.x, v.z) mirrors longitude — tapping Olympus Mons (226.2E) landed
# at ~313.8E next to Viking 1. Verify numerically for every site that
# R = Rx(lat) * Ry(atan2(-x, z)) sends the site vector to camera-facing +z.
import math
check("flyTo uses atan2(-v.x,v.z)", "Math.atan2(-v.x,v.z)" in html)
sites = re.findall(r"name:'([^']+)',(?:pano:'[^']+',panoCaption:'[^']+',)?lat:([\-0-9.]+),lon:([\-0-9.]+)", html)
check("11 sites+landmarks parsed", len(sites) == 11)
for name, lat_s, lon_s in sites:
    lat, lon = math.radians(float(lat_s)), math.radians(float(lon_s))
    v = (math.cos(lat) * math.cos(lon), math.sin(lat),
         -math.cos(lat) * math.sin(lon))  # latLon() simplified
    a, b = math.asin(v[1]), math.atan2(-v[0], v[2])
    # Ry(b) then Rx(a), matching three.js Euler XYZ (q = qx * qy)
    x1 = v[0] * math.cos(b) + v[2] * math.sin(b)
    y1, z1 = v[1], -v[0] * math.sin(b) + v[2] * math.cos(b)
    y2 = y1 * math.cos(a) - z1 * math.sin(a)
    z2 = y1 * math.sin(a) + z1 * math.cos(a)
    check(f"flyTo centers {name}",
          abs(x1) < 1e-9 and abs(y2) < 1e-9 and abs(z2 - 1) < 1e-9)

# Dragging must not select/highlight text
check("user-select none", "user-select:none" in html)
check("touch-action none", "touch-action:none" in html)

# Spin stops when interaction starts; starts zoomed out beneath the header
check("spin stops on pointerdown",
      bool(re.search(r"pointerdown.*?spinning=false", html, re.S)))
check("fit-to-viewport start", "fitDistance" in html and "baseOffsetY" in html)

# Big yellow landing dots
check("big marker dot", "SphereGeometry(.040" in html)

# Earth detail tiers fade by zoom (states, cities); country borders + major
# country names are persistent at every zoom incl. fully zoomed out
# (Andrew, Dec 20 2026 — zooming out faded them to a bare texture).
for token in ("./data/'+n+'.geojson", "['countries','states','cities']",
              "fade(z,2.55,2.05)", "fade(z,1.9,1.55)"):
    check(f"earth tier token {token}", token in html)
check("country borders persistent (no zoom fade)",
      "countryLines.material.opacity=.92" in html
      and "fade(z,3.9,3.35)" not in html)
check("country border dark underlay", "countryShadow" in html)
check("country names persistent zoomed out",
      "maxRank=z>3.6?2" in html and "if(z<=3.6){" not in html)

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

# No status bubble below the info card (Andrew, Dec 20 2026)
check("no status bubble", 'id="status"' not in html and "status.textContent" not in html)

# Zoom colour change pixelates/blurs, then fades in sharp (Dec 20 2026):
# new tile level fades in pixelated first, crossfades to sharp; zooming
# back out fades the patch away instead of snapping to the base texture.
for token in ("startPatchFade", "pixelTexture", "THREE.NearestFilter",
              "updatePatchFade()", "fadePatchOut", "patchLevel!==level"):
    check(f"patch fade token {token}", token in html)

# Consistent bright-orange Mars (Dec 20 2026): tile patches graded onto the
# bright-orange ramp so Viking brown-grey / CTX grey match the base texture
for token in ("gradeMarsCanvas(cnv)", "function gradeMarsCanvas",
              "'#c05a28'"):
    check(f"orange grade token {token}", token in html)

# Mars Street View: land at 6 sites inside real NASA 360 panoramas,
# padded equirectangular skyboxes vendored in public/panos/
for token in ("landBtn", "openPano", "panoSphere", "THREE.BackSide",
              "Loading HD panorama", "panoClose"):
    check(f"street view token {token}", token in html)
import glob
panos = sorted(os.path.basename(x) for x in glob.glob(
    os.path.join(ROOT, "public", "panos", "*.jpg")))
check("6 vendored panoramas", panos == ["curiosity.jpg", "insight.jpg",
      "opportunity.jpg", "perseverance.jpg", "spirit.jpg", "viking1.jpg"])
for name in panos:
    with open(os.path.join(ROOT, "public", "panos", name), "rb") as fh:
        check(f"pano {name} is JPEG", fh.read(2) == b"\xff\xd8")
check("6 sites carry pano field", html.count("panoCaption:'") == 6)

# Site/landmark names: beside dot zoomed out, underneath zoomed in,
# offset clear of the dot (Dec 20 2026)
for token in ("under=dotted&&z<=2.0", "translate(26px,-50%)",
              "translate(-50%,24px)"):
    check(f"label placement token {token}", token in html)
check("old overlapping site label gone", "translate(10px,-50%)" not in html)

# Earth landmarks: Everest, Niagara Falls, Eiffel Tower (Dec 20 2026)
for token in ("Mount Everest", "Niagara Falls", "Eiffel Tower",
              "landmarkHits", "cls:'landmark'"):
    check(f"landmark token {token}", token in html)


# v1.4.0 (Dec 25 2026): street-view sensitivity, sky pan, hints, dive, panos
check("no drag/zoom hints in 360", "panoHint" not in html
      and "Drag to look around" not in html
      and "pinch to zoom" not in html)
check("pano bar below Awake row", "top:calc(env(safe-area-inset-top,0px) + 72px)" in html)
check("street view 1:1 finger tracking", "hfov/innerWidth" in html
      and "vfov/innerHeight" in html and "sens=.16" not in html)
check("sky pans with planet (parallax)", "sky.rotation.y=-globe.rotation.y*.35" in html
      and "sky.add(new THREE.Points" in html)
check("slow blurred dive to point", "function updateDive" in html
      and "zoomOctaves*1900" in html and "blur(" in html)
# v1.4.2 (Dec 27 2026): POI dive is tile-paced — destination tiles prefetch
# during the ~6s flight and the soft landing holds until the final tile
# level is in (capped), instead of landing sharp on unloaded terrain.
for token in ("prefetchPatchTiles(s.lat,s.lon,toZ)", "finalTilesReady",
              "dive.dur+7000", "patchSpan(camera.position.z,lat)",
              "dive?220:700"):
    check(f"tile-paced dive token {token}", token in html)
check("pano preloads during dive, lands when ready",
      "loadPanoTexture(s).then" in html and "dive.pano&&!dive.ready" in html)
check("dive cancels on drag", "cancelDive()" in html)
# regenerated skyboxes are 8192 wide where big NASA sources exist
import struct
def jpeg_size(path):
    with open(path, "rb") as fh:
        data = fh.read()
    i = 2
    while i < len(data) - 9:
        if data[i] != 0xFF:
            i += 1; continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack(">HH", data[i + 5:i + 9])
            return w, h
        seg = struct.unpack(">H", data[i + 2:i + 4])[0]
        i += 2 + seg
    return None
for name in ("perseverance", "insight", "spirit", "viking1"):
    check(f"pano {name} 8192 wide",
          jpeg_size(os.path.join(ROOT, "public", "panos", name + ".jpg")) == (8192, 4096))

# v1.4.1 (Dec 25 2026): tap stays top-down, 360 only via explicit button;
# one finger pans and never zooms (stale/palm second touches fake a pinch)
check("tap stays top-down (flyTo default land=false)",
      "function flyTo(s,land=false)" in html
      and "flyTo(hit.object.userData.site)" in html
      and "Landing in 360" not in html)
check("360 switch is explicit button dive",
      "Switch to 360" in html
      and "flyTo(currentSite,true)" in html)
check("pano preloads while top-down, button reports readiness",
      "panoReady" in html and "360° Street View loading" in html)
check("one finger never zooms: stale pointer clear",
      html.count("if(e.isPrimary)") == 2
      and html.count("lostpointercapture") == 2)
check("one finger never zooms: palm-edge second touch ignored",
      "palmTouch" in html and html.count("palmTouch(e))return") == 2)
check("pinch from fixed baseline with deadzone (globe+pano)",
      "pinchBase.z*pinchBase.d/d" in html
      and "panoPinchBase.fov*panoPinchBase.d/d" in html
      and "Math.abs(d-pinchBase.d)>10" in html
      and "Math.abs(d-panoPinchBase.d)>10" in html)
check("pano one-finger guard + pitch clamp off the poles",
      "if(panoPointers.size!==1)return" in html and "-1.13,1.13" in html)

# v1.4.3 (Dec 27 2026): closing the POI info card flies back out to the
# full globe (reverse dive to fit distance, spin resumes) instead of
# only hiding the card and leaving the camera stuck zoomed in.
for token in ("function flyHome", "document.querySelector('#infoClose').onclick=flyHome",
              "home:true", "const toZ=fitDistance()",
              "if(home){userZoomed=false;spinning=true}",
              "!dive.home&&t>.8", "!dive.home&&!finalTilesReady"):
    check(f"poi close fly-home token {token}", token in html)
check("info close no longer only hides card",
      "#infoClose').onclick=()=>document.querySelector('#info').style.display='none'" not in html)
check("escape closes info via flyHome", "else if(document.querySelector('#info').style.display==='block')flyHome()" in html)

# v1.4.4 (Dec 27 2026): Earth zoom + loading % + Niagara fixes.
# Planet switch shows truthful byte-counted loading and swaps only when
# assets are in hand (no abrupt half-loaded cut); % capped at 99 until
# applied, 100 only when ready.
for token in ('id="loading"', 'id="loadBar"', 'id="loadPct"',
              "fetchWithProgress", "method:'HEAD'", "Math.min(99,Math.floor(done/total*100))",
              "showLoading(name+' ready',100)", "switchSeq",
              "buildEarthData(features)"):
    check(f"loading overlay token {token}", token in html)
check("old planet stays until swap (deferred planet assignment)",
      html.index("fetchWithProgress(j.url") < html.index("cancelDive();planet=p"))
# Earth POI sharpening: GIBS Blue Marble tile patch like Mars Trek tiles,
# dive holds soft until Earth tiles are in too.
for token in ("gibs.earthdata.nasa.gov", "BlueMarble_NextGeneration",
              "drawLayer('gibs',level)", "warm('gibs',level)",
              "patchTileSpan", "NASA GIBS Blue Marble"):
    check(f"earth tile patch token {token}", token in html)
check("finalTilesReady covers Earth (no mars-only guard)",
      "if(planet!=='mars'||z>2.45)return true" not in html
      and "function finalTilesReady" in html)
check("buildPatch covers both planets",
      "if(planet!=='mars'){if(patch)patch.visible=false" not in html
      and "forPlanet==='earth'" in html)
# Marker dots shrink with camera height, no huge dot at POI zoom.
check("marker scale height-aware", "(camera.position.z-1)/2.2,.035,1" in html
      and "(camera.position.z-.95)/2.4,.30,1" not in html)
# Pinch: real fingers are not palms; double-tap zoom on empty globe.
check("palm threshold relaxed for pinch fingers", "(e.width||0)>90" in html
      and "(e.width||0)>48" not in html)
check("double-tap zoom", "lastTap" in html and "camera.position.z*.5" in html)


# Grab-the-world panning (Andrew, Dec 29 2026): Mars 360 pan was too
# sensitive and horizontally inverted (yaw subtracted, pitch added).
# Both globe and pano now drag the surface WITH the finger on both axes
# at PAN_FACTOR of 1:1, with a damped release glide.
for token in ("const PAN_FACTOR=.55", "panoYaw+=dx", "globe.rotation.y+=dx",
              "PAN_FACTOR*hfov/innerWidth", "PAN_FACTOR*camera.position.z/focalPx",
              "globeVel", "panoVel", "Math.exp(-dtMs/220)"):
    check(f"pan token {token}", token in html)
check("inverted pano yaw gone", "panoYaw-=" not in html)
check("old globe sens gone", ".0038*Math.max" not in html)
# Sensitivity sanity: pano deg/px at fov 75 portrait ~0.055, globe at
# fit zoom ~0.26 deg/px max -- both well under the old rates.
import math as _m
hfov=2*_m.atan(_m.tan(_m.radians(75)/2)*(390/844))
check("pano deg/px calm", _m.degrees(.55*hfov/390) < 0.07)
focal=(844/2)/_m.tan(_m.radians(45)/2)
check("globe deg/px calm at fit", _m.degrees(.55*5.75/focal) < 0.30)

# Version trackers agree
version = open(os.path.join(ROOT, "VERSION")).read().strip()
tracker = json.load(open(os.path.join(ROOT, "public", "version.json")))
check("VERSION matches version.json", tracker["version"] == version)

# HD panorama swap (Dec 29 2026): blob URL must not be revoked before GPU
# upload, or Safari sticks on a ~144p mipmap that never sharpens.
for token in ("panoRenderer.initTexture(tex)", "await img.decode()",
              "maxTextureSize", "Loading HD panorama", "panoProg",
              "Math.min(devicePixelRatio,3)"):
    check(f"hd pano token {token}", token in html)
check("no revoke-before-upload pano path",
      "loader.loadAsync(url);URL.revokeObjectURL(url)" not in html)
check("partial coverage labeled", "290° arm-camera panorama (not full circle" in html
      and "342.5° Camera 1" in html)
def jpeg_size(path):
    data = open(path, "rb").read()
    i = 2
    while i < len(data) - 9:
        if data[i] != 0xFF: i += 1; continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            hgt = int.from_bytes(data[i + 5:i + 7], "big")
            w = int.from_bytes(data[i + 7:i + 9], "big")
            return w, hgt
        i += 2 + int.from_bytes(data[i + 2:i + 4], "big")
    return 0, 0
for name in panos:
    w, hgt = jpeg_size(os.path.join(ROOT, "public", "panos", name))
    check(f"pano {name} equirect 2:1 >=4096", w == 2 * hgt and w >= 4096)
if fails:
    print(f"{len(fails)} FAILURES"); sys.exit(1)
print("ALL PASS")
