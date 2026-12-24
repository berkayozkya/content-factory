"""
One-Time Official TikTok OAuth Linker (Sandbox / Content Posting Inbox API — Zero Ban Risk!)
(content-factory/publisher/auth_tiktok.py)

Run ONCE on your PC after creating a TikTok Developer App (Sandbox with `video.upload` scope
and Redirect URI `http://localhost:8765/callback`):
  python publisher/auth_tiktok.py --client-key YOUR_KEY --client-secret YOUR_SECRET

Saves persistent OAuth token + 365-day refresh token to `tokens/tiktok_kanal_1_fizik.json`.
"""
import argparse
import hashlib
import base64
import http.server
import json
import secrets
import urllib.parse
import webbrowser
from pathlib import Path

import requests

FACTORY_DIR = Path(__file__).resolve().parent.parent
TOKEN_OUT = FACTORY_DIR / "tokens" / "tiktok_kanal_1_fizik.json"
REDIRECT_URI = "https://content-factory-telegram.mini-arcade-berkayozkya.workers.dev/tiktok-callback"


def main() -> None:
    p = argparse.ArgumentParser(description="Link KineticSim Lab TikTok account via Official OAuth")
    p.add_argument("--client-key", required=True)
    p.add_argument("--client-secret", required=True)
    args = p.parse_args()

    state = secrets.token_hex(12)

    params = {
        "client_key": args.client_key,
        "scope": "user.info.basic,video.upload",
        "response_type": "code",
        "redirect_uri": REDIRECT_URI,
        "state": state,
    }
    auth_url = "https://www.tiktok.com/v2/auth/authorize/?" + urllib.parse.urlencode(params, safe=",")
    captured = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path != "/callback":
                self.send_response(204)
                self.end_headers()
                return
            q = urllib.parse.parse_qs(parsed.query)
            captured["code"] = (q.get("code") or [""])[0]
            captured["error"] = (q.get("error") or [""])[0]
            captured["done"] = True
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"<h2>TikTok baglantisi tamamlandi! Bu sekmeyi kapatabilirsiniz.</h2>")

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 8765), Handler)
    print(f"\nOpening TikTok Official Authorization URL:\n{auth_url}\n")
    webbrowser.open(auth_url)
    while not captured.get("done"):
        srv.handle_request()
    srv.server_close()

    if captured.get("error") or not captured.get("code"):
        raise RuntimeError(f"TikTok authorization failed: {captured}")

    tr = requests.post(
        "https://open.tiktokapis.com/v2/oauth/token/",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        data={
            "client_key": args.client_key,
            "client_secret": args.client_secret,
            "code": captured["code"],
            "grant_type": "authorization_code",
            "redirect_uri": REDIRECT_URI,
        },
        timeout=20,
    ).json()

    if "access_token" not in tr:
        raise RuntimeError(f"TikTok token exchange failed: {tr}")

    payload = {
        "client_key": args.client_key,
        "client_secret": args.client_secret,
        "access_token": tr["access_token"],
        "refresh_token": tr.get("refresh_token", ""),
        "open_id": tr.get("open_id", ""),
        "expires_in": tr.get("expires_in", 86400),
    }
    TOKEN_OUT.parent.mkdir(parents=True, exist_ok=True)
    TOKEN_OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"SUCCESS! Saved TikTok persistent token -> {TOKEN_OUT}")


if __name__ == "__main__":
    main()
