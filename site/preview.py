"""Serve only the review site and untouched legacy replay on loopback."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
PORT = 8765


class PreviewHandler(SimpleHTTPRequestHandler):
    def send_head(self):
        if urlsplit(self.path).path == "/":
            self.send_response(302)
            self.send_header("Location", "/site/")
            self.end_headers()
            return None
        return super().send_head()

    def translate_path(self, path):
        route = urlsplit(path).path
        if route.startswith("/swm/public/"):
            # Historical deployment mount expected by web/js/latent.js.
            route = "/web/" + route.removeprefix("/swm/")
        target = Path(super().translate_path(route)).resolve()
        if any(target.is_relative_to(ROOT / name) for name in ("site", "web")):
            return str(target)
        return str(ROOT / ".review-preview-not-found")

    def list_directory(self, path):
        self.send_error(404)
        return None


if __name__ == "__main__":
    handler = partial(PreviewHandler, directory=str(ROOT))
    with ThreadingHTTPServer(("127.0.0.1", PORT), handler) as server:
        print(f"Local review: http://127.0.0.1:{PORT}/site/", flush=True)
        server.serve_forever()
