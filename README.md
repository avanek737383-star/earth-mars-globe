# Earth & Mars Globe

Andrew's idea (Dec 14, 2026): a Google-Earth-like 3D globe, self-hosted on the NUC, no ads, Mars first.

- Drag to orbit, scroll/pinch to zoom, auto-spin toggle.
- Mars landing-site markers + fly-to buttons (Perseverance, Curiosity, InSight, Opportunity, Spirit, Viking 1, Olympus Mons, Valles Marineris) with NASA mission links for surface panoramas.
- Earth toggle. Light/dark follows system.
- Textures: Solar System Scope 2K (CC BY 4.0, solarsystemscope.com). Three.js MIT, vendored.
- NASA Mars Trek WMTS tiles (v1.1.0): zooming Mars streams real tiles onto a spherical patch — Viking MDIM 2.1 color to L7, MRO CTX 5 m mosaic to L11 composited over Viking, MGS MOLA relief selectable. No key, open CORS, attribution in HUD. Cesium Mars terrain needs ion token, skipped.
- Serve: `python3 server.py` → 127.0.0.1:8471, Tailscale Serve HTTPS.
