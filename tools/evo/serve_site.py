"""Lightweight local HTTP server for the FlowEvo WebUSB installer (`site_evo/`).

Serves `Z:\\flow-evo\\site_evo` over `http://127.0.0.1:8765/` (a browser secure context
so Chrome/Edge enables WebUSB `navigator.usb`) and opens the installer page automatically.

Usage:
    python -B tools/evo/serve_site.py
    python -B tools/evo/serve_site.py --port 8765 --no-open
"""

import argparse
import functools
import http.server
import os
import sys
import threading
import webbrowser

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(_THIS_DIR))
DEFAULT_SITE_DIR = os.path.join(_REPO_ROOT, "site_evo")
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8765


class FlowEvoHandler(http.server.SimpleHTTPRequestHandler):
    """Static handler with clean MIME types and no-cache headers for local FlowEvo serving."""

    extensions_map = dict(http.server.SimpleHTTPRequestHandler.extensions_map)
    extensions_map.update({
        ".html": "text/html; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".js": "application/javascript; charset=utf-8",
        ".json": "application/json; charset=utf-8",
        ".svg": "image/svg+xml",
        ".png": "image/png",
        ".py": "text/plain; charset=utf-8",
        ".8xv": "application/octet-stream",
        ".8xv2": "application/octet-stream",
        ".8xp2": "application/octet-stream",
        ".8xg2": "application/octet-stream",
        ".8xl2": "application/octet-stream",
        ".8xm2": "application/octet-stream",
        ".8xy2": "application/octet-stream",
        ".b84": "application/octet-stream",
        ".b842": "application/octet-stream",
        ".zip": "application/zip",
    })

    def end_headers(self):
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        super().end_headers()

    def log_message(self, fmt, *args):
        if getattr(self.server, "quiet", False):
            return
        super().log_message(fmt, *args)


def create_server(site_dir=None, host=DEFAULT_HOST, port=DEFAULT_PORT, quiet=False):
    """Create and bind a `ThreadingHTTPServer` serving `site_dir`."""
    root = os.path.abspath(site_dir or DEFAULT_SITE_DIR)
    if not os.path.isdir(root):
        raise FileNotFoundError("site_evo directory not found: %s" % root)
    handler = functools.partial(FlowEvoHandler, directory=root)
    server = http.server.ThreadingHTTPServer((host, int(port)), handler)
    server.quiet = bool(quiet)
    return server


def main(argv=None):
    parser = argparse.ArgumentParser(description="Serve FlowEvo site_evo/ locally for WebUSB.")
    parser.add_argument("--host", default=DEFAULT_HOST, help="Bind address (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Port number (default: 8765)")
    parser.add_argument("--dir", default=DEFAULT_SITE_DIR, help="Directory to serve (default: site_evo/)")
    parser.add_argument("--no-open", action="store_true", help="Do not auto-open the web browser")
    parser.add_argument("--quiet", action="store_true", help="Suppress HTTP access logs")
    args = parser.parse_args(argv)

    port = args.port
    server = None
    for attempt in range(10):
        try:
            server = create_server(site_dir=args.dir, host=args.host, port=port, quiet=args.quiet)
            break
        except OSError:
            port += 1
    if server is None:
        sys.stderr.write("Error: could not bind %s:%d..%d\n" % (args.host, args.port, args.port + 9))
        return 1

    actual_port = server.server_address[1]
    url = "http://%s:%d/" % (args.host, actual_port)
    print("FlowEvo local installer server running at: %s" % url, flush=True)
    print("Serving directory: %s" % os.path.abspath(args.dir), flush=True)
    print("Press Ctrl+C to stop.", flush=True)

    if not args.no_open:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping FlowEvo local server.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
