"""
One-Time Official YouTube OAuth Linker (Per Brand Channel — Zero Ban Risk!)
(content-factory/publisher/auth_youtube.py)

Run ONCE on your PC for each of your 3 YouTube Brand Channels, then copy the `tokens/`
folder to your VPS (keeps all 3 channels 100% isolated with separate OAuth refresh tokens!):

  python publisher/auth_youtube.py --channel kanal_1_fizik
  python publisher/auth_youtube.py --channel kanal_2_bilgi_soru
  python publisher/auth_youtube.py --channel kanal_3_ingilizce
"""
import argparse
import json
import sys
from pathlib import Path

FACTORY_DIR = Path(__file__).resolve().parent.parent
CONFIG_FILE = FACTORY_DIR / "config" / "channels.json"
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Link one YouTube Brand Channel via Official Google OAuth")
    parser.add_argument("--channel", required=True, choices=["kanal_1_fizik", "kanal_2_bilgi_soru", "kanal_3_ingilizce"])
    args = parser.parse_args()

    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
    except ImportError:
        print("ERROR: Install YouTube API libraries first:\n  pip install google-api-python-client google-auth-oauthlib")
        sys.exit(1)

    cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    yt_cfg = cfg["channels"][args.channel]["youtube"]
    secrets_path = FACTORY_DIR / yt_cfg["client_secrets_file"]
    token_path = FACTORY_DIR / yt_cfg["token_file"]

    if not secrets_path.exists():
        print(f"ERROR: Missing Google OAuth client secrets file:\n  {secrets_path}")
        print("Download Desktop OAuth Client JSON from Google Cloud Console and save it there.")
        sys.exit(1)

    print(f"\n=== Linking YouTube Channel: {args.channel} ===")
    print("IMPORTANT: In the browser popup, pick the EXACT Brand Channel for this slot!\n")

    flow = InstalledAppFlow.from_client_secrets_file(str(secrets_path), SCOPES)
    import webbrowser, shutil
    chrome_cands = [
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    ]
    chrome_exe = next((str(p) for p in chrome_cands if p.exists()), None)
    if chrome_exe:
        webbrowser.register("chrome_direct", None, webbrowser.BackgroundBrowser(chrome_exe), preferred=True)
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent", open_browser=True)

    token_path.parent.mkdir(parents=True, exist_ok=True)
    token_path.write_text(creds.to_json(), encoding="utf-8")

    # Verify which YouTube channel was linked!
    yt = build("youtube", "v3", credentials=creds)
    resp = yt.channels().list(part="snippet", mine=True).execute()
    items = resp.get("items", [])
    ch_name = items[0]["snippet"]["title"] if items else "UNKNOWN"
    ch_id = items[0]["id"] if items else "?"

    print(f"SUCCESS! Linked '{ch_name}' ({ch_id}) -> {token_path}")
    print(f"Now set youtube.enabled = true for '{args.channel}' inside config/channels.json.")


if __name__ == "__main__":
    main()
