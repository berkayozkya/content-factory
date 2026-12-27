"""
One-Time Official TikTok OAuth Linker (Sandbox / Content Posting Inbox API — Zero Ban Risk!)
(content-factory/publisher/auth_tiktok.py)

Usage:
  python publisher/auth_tiktok.py                             # Reuses saved client_key/secret & opens Chrome
  python publisher/auth_tiktok.py --sync-github               # Also updates GitHub Secret TIKTOK_TOKEN_FIZIK!
  python publisher/auth_tiktok.py --client-key K --client-secret S
"""
import argparse
import http.server
import json
import os
import secrets
import shutil
import subprocess
import time
import urllib.parse
import webbrowser
from pathlib import Path

import requests

FACTORY_DIR = Path(__file__).resolve().parent.parent
TOKEN_OUT = FACTORY_DIR / "tokens" / "tiktok_kanal_1_fizik.json"
REDIRECT_URI = "https://content-factory-telegram.mini-arcade-berkayozkya.workers.dev/tiktok-callback"
GITHUB_REPO = "berkayozkya/content-factory"


def _open_in_chrome(url: str) -> None:
    chrome_candidates = [
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
        Path(os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe")),
    ]
    for cp in chrome_candidates:
        if cp.exists():
            subprocess.Popen([str(cp), url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
    webbrowser.open(url)


def _sync_secret_to_github(payload_str: str, secret_name: str = "TIKTOK_TOKEN_FIZIK") -> None:
    p = subprocess.run(
        ["git", "credential", "fill"],
        input="protocol=https\nhost=github.com\n\n",
        capture_output=True,
        text=True,
    )
    tok = ""
    for line in p.stdout.splitlines():
        if line.startswith("password="):
            tok = line.split("=", 1)[1].strip()
            break
    if not tok:
        print("WARN: Could not read GitHub PAT from git credential manager.")
        return

    if shutil.which("gh"):
        env = dict(os.environ)
        env["GH_TOKEN"] = tok
        res = subprocess.run(
            ["gh", "secret", "set", secret_name, "--repo", GITHUB_REPO],
            input=payload_str,
            text=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            env=env,
        )
        if res.returncode == 0:
            print(f"SUCCESS! Synced {secret_name} to GitHub Actions Secrets ({GITHUB_REPO}).")
            return

    # Pure Python NaCl fallback if gh CLI isn't on PATH
    import base64
    from nacl import encoding, public

    hdr = {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"}
    pk = requests.get(f"https://api.github.com/repos/{GITHUB_REPO}/actions/secrets/public-key", headers=hdr, timeout=15).json()
    pub_key = public.PublicKey(pk["key"].encode("utf-8"), encoding.Base64Encoder())
    enc_val = base64.b64encode(public.SealedBox(pub_key).encrypt(payload_str.encode("utf-8"))).decode("utf-8")
    r = requests.put(
        f"https://api.github.com/repos/{GITHUB_REPO}/actions/secrets/{secret_name}",
        headers=hdr,
        json={"encrypted_value": enc_val, "key_id": pk["key_id"]},
        timeout=15,
    )
    if r.status_code in (201, 204):
        print(f"SUCCESS! Synced {secret_name} to GitHub Actions Secrets ({GITHUB_REPO}).")
    else:
        print(f"WARN: GitHub Secret upload failed (HTTP {r.status_code}): {r.text[:200]}")


def _serve_until_done(srv: http.server.BaseHTTPRequestHandler, captured: dict) -> None:
    while not captured.get("done"):
        try:
            srv.handle_request()
        except OSError:
            break


def main() -> None:
    p = argparse.ArgumentParser(description="Link KineticSim Lab TikTok account via Official OAuth")
    p.add_argument("--client-key", default="")
    p.add_argument("--client-secret", default="")
    p.add_argument("--sync-github", action="store_true", help="Upload refreshed token JSON to GitHub Secret TIKTOK_TOKEN_FIZIK")
    args = p.parse_args()

    ck = args.client_key.strip()
    cs = args.client_secret.strip()
    if (not ck or not cs) and TOKEN_OUT.exists():
        old = json.loads(TOKEN_OUT.read_text(encoding="utf-8"))
        ck = ck or str(old.get("client_key", "")).strip()
        cs = cs or str(old.get("client_secret", "")).strip()
    if not ck or not cs:
        raise SystemExit("ERROR: Provide --client-key and --client-secret (or keep existing tokens/tiktok_kanal_1_fizik.json).")

    state = secrets.token_hex(12)

    params = {
        "client_key": ck,
        "scope": "user.info.basic,video.upload",
        "response_type": "code",
        "redirect_uri": REDIRECT_URI,
        "state": state,
    }
    auth_url = "https://www.tiktok.com/v2/auth/authorize/?" + urllib.parse.urlencode(params, safe=",")
    captured = {}

    import socket
    import threading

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
            self.wfile.write("<h2>TikTok bağlantısı tamamlandı! Bu sekmeyi kapatabilirsiniz.</h2>".encode("utf-8"))

        def log_message(self, *a):
            pass

    class _ServerV4(http.server.ThreadingHTTPServer):
        allow_reuse_address = True

    class _ServerV6(http.server.ThreadingHTTPServer):
        address_family = socket.AF_INET6
        allow_reuse_address = True

    servers = [_ServerV4(("127.0.0.1", 8765), Handler)]
    try:
        servers.append(_ServerV6(("::1", 8765), Handler))
    except OSError:
        pass

    for s in servers:
        s.timeout = 0.5
        threading.Thread(target=lambda srv=s: _serve_until_done(srv, captured), daemon=True).start()

    print(f"\nOpening TikTok Official Authorization URL in Chrome (listening on IPv4+IPv6 localhost:8765)...\n", flush=True)
    _open_in_chrome(auth_url)
    while not captured.get("done"):
        time.sleep(0.25)
    for s in servers:
        s.server_close()

    if captured.get("error") or not captured.get("code"):
        raise RuntimeError(f"TikTok authorization failed: {captured}")

    tr = requests.post(
        "https://open.tiktokapis.com/v2/oauth/token/",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        data={
            "client_key": ck,
            "client_secret": cs,
            "code": captured["code"],
            "grant_type": "authorization_code",
            "redirect_uri": REDIRECT_URI,
        },
        timeout=20,
    ).json()

    if "access_token" not in tr:
        raise RuntimeError(f"TikTok token exchange failed: {tr}")

    payload = {
        "client_key": ck,
        "client_secret": cs,
        "access_token": tr["access_token"],
        "refresh_token": tr.get("refresh_token", ""),
        "open_id": tr.get("open_id", ""),
        "expires_in": int(tr.get("expires_in", 86400)),
        "refresh_expires_in": int(tr.get("refresh_expires_in", 31536000)),
        "updated_at": int(time.time()),
    }
    payload_str = json.dumps(payload, indent=2)
    TOKEN_OUT.parent.mkdir(parents=True, exist_ok=True)
    TOKEN_OUT.write_text(payload_str, encoding="utf-8")
    print(f"SUCCESS! Saved TikTok persistent token -> {TOKEN_OUT} (expires_in={payload['expires_in']}s, refresh_expires_in={payload['refresh_expires_in']}s)")
    if args.sync_github:
        _sync_secret_to_github(payload_str)


if __name__ == "__main__":
    main()
