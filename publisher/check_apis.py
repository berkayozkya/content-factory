"""
Non-Destructive Live API Connectivity & Token Health Checker
(content-factory/publisher/check_apis.py)

Performs read-only official API pings (ZERO uploads, ZERO state changes) for:
  - All 3 YouTube Channels (Data API v3 channels.list mine=True)
  - All 3 Instagram Accounts (Graph API v21.0 GET /me)
  - TikTok Kanal 1 (OAuth token check + GET /v2/user/info/ — verifies refresh rotation!)
  - Telegram Bot (getMe)

NEVER prints secrets or raw tokens!
"""
import json
import os
import sys
from pathlib import Path

import requests

FACTORY_DIR = Path(__file__).resolve().parent.parent
PUB_DIR = Path(__file__).resolve().parent
CONFIG_FILE = FACTORY_DIR / "config" / "channels.json"
if str(PUB_DIR) not in sys.path:
    sys.path.insert(0, str(PUB_DIR))


def check_youtube(ch_key: str, token_rel: str) -> bool:
    tok_p = FACTORY_DIR / token_rel
    if not tok_p.exists():
        print(f"  [YOUTUBE FAIL] {ch_key}: token file missing ({token_rel})")
        return False
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build

        creds = Credentials.from_authorized_user_file(str(tok_p))
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
        yt = build("youtube", "v3", credentials=creds)
        res = yt.channels().list(part="snippet", mine=True).execute()
        items = res.get("items") or []
        if not items:
            print(f"  [YOUTUBE FAIL] {ch_key}: no channel returned")
            return False
        sn = items[0]["snippet"]
        print(f"  [YOUTUBE OK]   {ch_key}: {sn.get('title')} (id={items[0]['id']})")
        return True
    except Exception as ex:
        print(f"  [YOUTUBE FAIL] {ch_key}: {ex}")
        return False


def check_instagram(ch_key: str, ig_cfg: dict) -> bool:
    tok = os.environ.get(ig_cfg["access_token_env"], "").strip()
    if not tok:
        print(f"  [INSTAGRAM FAIL] {ch_key}: env {ig_cfg['access_token_env']} is empty")
        return False
    base = "https://graph.instagram.com/v21.0" if tok.startswith("IG") else "https://graph.facebook.com/v21.0"
    ig_uid = str(ig_cfg.get("ig_user_id") or "").strip()
    endpoint = f"{base}/{ig_uid}" if (ig_uid and "graph.facebook.com" in base) else f"{base}/me"
    fields = "id,username" if "graph.facebook.com" in base else "user_id,id,username"
    try:
        r = requests.get(
            endpoint,
            params={"fields": fields, "access_token": tok},
            timeout=15,
        )
        d = r.json()
        if r.status_code == 200 and (d.get("username") or d.get("id")):
            exp_info = ""
            if "graph.facebook.com" in base:
                try:
                    dt = requests.get(
                        f"{base}/debug_token",
                        params={"input_token": tok, "access_token": tok},
                        timeout=10,
                    ).json().get("data") or {}
                    ea = int(dt.get("expires_at") or 0)
                    da = int(dt.get("data_access_expires_at") or 0)
                    ttype = dt.get("type", "?")
                    import datetime as _dt
                    ea_s = "NEVER" if ea == 0 else _dt.datetime.fromtimestamp(ea, _dt.timezone.utc).strftime("%Y-%m-%d")
                    da_s = "NEVER" if da == 0 else _dt.datetime.fromtimestamp(da, _dt.timezone.utc).strftime("%Y-%m-%d")
                    exp_info = f" | type={ttype} expires={ea_s} data_access={da_s}"
                except Exception:
                    pass
            print(f"  [INSTAGRAM OK]   {ch_key}: @{d.get('username', '?')} (id={d.get('user_id') or d.get('id')}){exp_info}")
            return True
        err = d.get("error") or d
        print(f"  [INSTAGRAM FAIL] {ch_key}: HTTP {r.status_code} -> {err}")
        return False
    except Exception as ex:
        print(f"  [INSTAGRAM FAIL] {ch_key}: {ex}")
        return False


def check_tiktok(ch_key: str, tt_cfg: dict) -> bool:
    z_key = os.environ.get(tt_cfg.get("zernio_api_key_env", "ZERNIO_API_KEY"), "").strip()
    if z_key:
        try:
            r = requests.get(
                "https://zernio.com/api/v1/accounts",
                headers={"Authorization": f"Bearer {z_key}"},
                timeout=20,
            )
            d = r.json()
            accs = d.get("accounts") if isinstance(d, dict) else d
            for acc in accs or []:
                if str(acc.get("platform", "")).lower() == "tiktok" and acc.get("isActive", True):
                    uname = acc.get("username") or acc.get("displayName") or "connected"
                    aid = acc.get("_id") or acc.get("id") or "?"
                    print(f"  [TIKTOK DIRECT OK] {ch_key}: @{uname} via Zernio (accountId={aid})")
                    return True
            print(f"  [TIKTOK DIRECT FAIL] {ch_key}: no active TikTok account found in Zernio")
            return False
        except Exception as ex:
            print(f"  [TIKTOK DIRECT FAIL] {ch_key}: {ex}")
            return False

    raw = os.environ.get(tt_cfg["access_token_env"], "").strip()
    if not raw:
        print(f"  [TIKTOK FAIL]    {ch_key}: env {tt_cfg['access_token_env']} is empty")
        return False
    try:
        from upload_tiktok import _resolve_fresh_access_token

        bearer = _resolve_fresh_access_token(raw)
        if not bearer:
            print(f"  [TIKTOK FAIL]    {ch_key}: could not resolve access token")
            return False
        r = requests.get(
            "https://open.tiktokapis.com/v2/user/info/",
            params={"fields": "open_id,display_name"},
            headers={"Authorization": f"Bearer {bearer}"},
            timeout=20,
        )
        d = r.json()
        err = d.get("error") or {}
        if r.status_code == 200 and err.get("code") == "ok":
            u = (d.get("data") or {}).get("user") or {}
            print(f"  [TIKTOK OK]      {ch_key}: {u.get('display_name') or u.get('username') or 'connected'} (open_id={str(u.get('open_id', ''))[:10]}...)")
            return True
        print(f"  [TIKTOK FAIL]    {ch_key}: HTTP {r.status_code} -> {err}")
        return False
    except Exception as ex:
        print(f"  [TIKTOK FAIL]    {ch_key}: {ex}")
        return False


def main() -> None:
    cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    print("=== LIVE NON-DESTRUCTIVE MULTI-PLATFORM API CHECK ===")
    ok_all = True
    for ch_key, cdef in cfg["channels"].items():
        print(f"\n[{ch_key}] {cdef['display_name']}")
        if cdef["youtube"].get("enabled"):
            ok_all &= check_youtube(ch_key, cdef["youtube"]["token_file"])
        if cdef["instagram"].get("enabled"):
            ok_all &= check_instagram(ch_key, cdef["instagram"])
        tt = cdef.get("tiktok") or {}
        if tt.get("enabled"):
            ok_all &= check_tiktok(ch_key, tt)

    tg_tok = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if tg_tok:
        try:
            r = requests.get(f"https://api.telegram.org/bot{tg_tok}/getMe", timeout=10).json()
            if r.get("ok"):
                print(f"\n[TELEGRAM OK]    @{r['result'].get('username')}")
            else:
                print(f"\n[TELEGRAM FAIL]  {r}")
                ok_all = False
        except Exception as ex:
            print(f"\n[TELEGRAM FAIL]  {ex}")
            ok_all = False

    # Verify ACTIONS_SECRETS_PAT (or MEDIA_STAGE_PAT) can actually update TIKTOK_TOKEN_FIZIK secret on this repo!
    pat = (os.environ.get("ACTIONS_SECRETS_PAT") or os.environ.get("MEDIA_STAGE_PAT") or "").strip()
    pat_lbl = "ACTIONS_SECRETS_PAT" if os.environ.get("ACTIONS_SECRETS_PAT", "").strip() else "MEDIA_STAGE_PAT"
    gh_repo = os.environ.get("GITHUB_REPOSITORY", "berkayozkya/content-factory").strip()
    if pat:
        try:
            rs = requests.get(
                f"https://api.github.com/repos/{gh_repo}/actions/secrets/public-key",
                headers={"Authorization": f"Bearer {pat}", "Accept": "application/vnd.github+json"},
                timeout=15,
            )
            if rs.status_code == 200:
                print(f"[SECRET ROTATION OK] {pat_lbl} has Actions Secrets access on {gh_repo}!")
            else:
                print(f"[SECRET ROTATION FAIL] {pat_lbl} HTTP {rs.status_code} on {gh_repo}/actions/secrets/public-key (TikTok rotated refresh_token CANNOT be saved!)")
                ok_all = False
        except Exception as ex:
            print(f"[SECRET ROTATION FAIL] {ex}")
            ok_all = False

    print("\n=== SUMMARY:", "ALL APIS GREEN (100% READY)!" if ok_all else "SOME APIS NEED ATTENTION ===")
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
