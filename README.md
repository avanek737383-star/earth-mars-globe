# Earth & Mars Globe

Andrew's idea (Dec 14, 2026): a Google-Earth-like 3D globe, self-hosted on the NUC, no ads, Mars first.

- One header row: Mars (left), Earth (center), zoom +/− (right). Starts zoomed out with the whole globe visible beneath the header; auto-spin stops the moment you click/tap-drag (or pinch/scroll), and dragging never selects text.
- Mars: big yellow landing-site dots with name labels — tap one to fly there (Perseverance, Curiosity, InSight, Opportunity, Spirit, Viking 1, Olympus Mons, Valles Marineris), with NASA mission links for surface panoramas. No landing-sites panel.
- Mars zoom detail is Auto-only (no layer picker): NASA Mars Trek WMTS tiles stream onto a spherical patch as you dive in — Viking MDIM 2.1 color to L7, MRO CTX 5 m mosaic to L11 composited over Viking. No key, open CORS, attribution on screen. Cesium Mars terrain needs an ion token, skipped.
- Earth: bundled Natural Earth (public domain) GeoJSON in `public/data/`, simplified and vendored — no API keys. Zoom in and layers reveal in order: country outlines + labels, then states/provinces, then cities (100k+ population plus national capitals); zoom back out and they fade away in reverse. Regenerate with `tools/simplify_earth.py` from Natural Earth Vector GeoJSON exports.
- Textures: Solar System Scope 2K (CC BY 4.0, solarsystemscope.com). Three.js MIT, vendored. Light/dark follows system.
- Serve: `python3 server.py` → 127.0.0.1:8471, Tailscale Serve HTTPS.
- Version: see `VERSION` / `public/version.json` (v1.2.0, Dec 14, 2026).
