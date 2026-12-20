# Earth & Mars Globe

Andrew's idea (Dec 14, 2026): a Google-Earth-like 3D globe, self-hosted on the NUC, no ads, Mars first.

- Floating controls, no header bar (v1.2.1, Dec 15, 2026): the Mars/Earth switcher floats top-left on the same level as the Service Launcher's Awake pill + ✕ (safe-area + 10px, 52px tall), compact so Earth never hides underneath them; zoom +/− floats below it. Starts zoomed out with the whole globe visible beneath the controls; auto-spin stops the moment you click/tap-drag (or pinch/scroll), and dragging never selects text.
- Mars: big yellow landing-site dots with name labels — tap one to fly there (Perseverance, Curiosity, InSight, Opportunity, Spirit, Viking 1, Olympus Mons, Valles Marineris; v1.2.1 fixed a mirrored-longitude fly-to sign bug that landed Olympus Mons next to Viking 1), with NASA mission links for surface panoramas. No landing-sites panel.
- Mars zoom detail is Auto-only (no layer picker): NASA Mars Trek WMTS tiles stream onto a spherical patch as you dive in — Viking MDIM 2.1 color to L7, MRO CTX 5 m mosaic to L11 composited over Viking. No key, open CORS, attribution on screen. Cesium Mars terrain needs an ion token, skipped.
- Earth: bundled Natural Earth (public domain) GeoJSON in `public/data/`, simplified and vendored — no API keys. Country outlines + major country labels are persistent at every zoom including fully zoomed out (v1.2.3, Dec 20 2026 — they used to fade away zooming out); zoom in and detail layers reveal in order: states/provinces, then cities (100k+ population plus national capitals), fading away in reverse. Regenerate with `tools/simplify_earth.py` from Natural Earth Vector GeoJSON exports.
- Textures: Solar System Scope 2K (CC BY 4.0, solarsystemscope.com). Three.js MIT, vendored. Light/dark follows system.
- Serve: `python3 server.py` → 127.0.0.1:8471, Tailscale Serve HTTPS.
- v1.2.2 (Dec 20, 2026): bottom status bubble removed (info card sits at the bottom edge on phones); a zoom tile-level colour change fades in pixelated/blurred first, then crossfades sharp, and zooming back out fades the tiles away instead of snapping to the base texture.
- v1.2.3 (Dec 20, 2026): Earth country borders (white over a dark underlay, readable on ice/desert) and major country names no longer fade out when zooming out — persistent at every zoom; only states/cities detail tiers fade.
- Version: see `VERSION` / `public/version.json` (v1.2.3, Dec 20, 2026).
