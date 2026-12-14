#!/usr/bin/env python3
import http.server, functools, os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "public"))
http.server.ThreadingHTTPServer(("127.0.0.1", 8471), functools.partial(http.server.SimpleHTTPRequestHandler)).serve_forever()
