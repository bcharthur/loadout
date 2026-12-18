"""Loadout Asset Studio — start a local, read-only browser for installed DDS textures.

Usage:
  python asset_studio.py
  python asset_studio.py --data "D:\\Steam\\steamapps\\common\\Loadout Beta\\Data"
  python asset_studio.py --no-browser

Does not modify the game, Steam, its login or any .ARC/.ind file.
"""
from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
import threading
from urllib.parse import parse_qs, urlsplit
import webbrowser

from studio.assets import AssetLibrary, BETA_INDEX_SHA256, TEXTURE_ARC

DEFAULT_DATA = Path(r"D:\Steam\steamapps\common\Loadout Beta\Data")
PAGE = Path(__file__).parent / "studio" / "web" / "index.html"
ARENA = Path(__file__).parent / "studio" / "web" / "arena.html"


def make_handler(library: AssetLibrary):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            # Avoid logging untrusted request bodies, tokens or local paths.
            print("[AssetStudio]", self.address_string(), fmt % args)

        def reply(self, body: bytes, code: int = 200, mime: str = "application/json; charset=utf-8"):
            self.send_response(code)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self'; object-src 'none'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)

        def json_reply(self, value, code=200):
            self.reply(json.dumps(value, ensure_ascii=False).encode(), code)

        def do_GET(self):
            parsed = urlsplit(self.path)
            path = parsed.path
            params = parse_qs(parsed.query)
            try:
                if path == "/":
                    return self.reply(PAGE.read_bytes(), mime="text/html; charset=utf-8")
                if path == "/arena":
                    return self.reply(ARENA.read_bytes(), mime="text/html; charset=utf-8")
                if path == "/api/status":
                    return self.json_reply({
                        "version": "0.2.0", "game": "Loadout Campaign Beta (448550)",
                        "index_hash": BETA_INDEX_SHA256, "textures": len(library.textures),
                        "archives": len(library.index), "botwave_references": len(library.map_references),
                        "mode": "read-only; client original non modifié",
                    })
                if path == "/api/maps":
                    return self.json_reply({"map_datasets": library.map_references,
                        "note": "Noms de datasets, pas des niveaux jouables dans ce studio."})
                if path == "/api/textures":
                    def numeric(name, default, upper):
                        raw = params.get(name, [str(default)])[0]
                        try: return min(max(int(raw), 0), upper)
                        except (TypeError, ValueError): return default
                    offset = numeric("offset", 0, 100000)
                    limit = numeric("limit", 48, 96)
                    results = library.list_textures(
                        params.get("q", [""])[0], params.get("format", [""])[0],
                        numeric("min", 0, 16384))
                    formats = sorted(set(t.format for t in library.textures))
                    return self.json_reply({"total": len(results), "offset": offset,
                        "formats": formats, "items": [t.as_json() for t in results[offset:offset+limit]]})
                # Explicit routing; never resolve URL components as filesystem paths.
                parts = path.strip("/").split("/")
                if (len(parts) == 4 and parts[:2] == ["api", "texture"]
                    and parts[3] in ("thumb.png", "full.png")):
                    key = parts[2].upper()
                    raw = library.preview(key, full=(parts[3] == "full.png"))
                    return self.reply(raw, mime="image/png")
                self.json_reply({"error": "Route inconnue"}, 404)
            except KeyError:
                self.json_reply({"error": "Texture absente"}, 404)
            except (OSError, RuntimeError, ValueError, SyntaxError) as exc:
                # Pillow may raise OSError for unsupported DDS compression.
                self.json_reply({"error": f"Prévisualisation indisponible : {exc}"}, 422)

        def do_POST(self):
            self.json_reply({"error": "Mode lecture seule"}, 405)

    return Handler


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--port", type=int, default=8767)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args(argv)
    if args.port < 1024 or args.port > 65535:
        parser.error("Port requis entre 1024 et 65535")
    print("Loadout Asset Studio 0.2 — lecture seule", flush=True)
    print("Chargement des index et en-têtes DDS...", flush=True)
    library = AssetLibrary(args.data)
    print(f"{len(library.textures)} textures DDS et {len(library.map_references)} noms BotWave détectés.", flush=True)
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(library))
    except OSError as exc:
        raise SystemExit(f"Port local {args.port} indisponible : {exc}") from exc
    server.daemon_threads = True
    url = f"http://127.0.0.1:{args.port}/"
    print(f"Ouvrir {url} — Ctrl+C pour arrêter.", flush=True)
    if not args.no_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        print("\nArrêt du studio.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
