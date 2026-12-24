"""
Official YouTube Data API v3 Shorts Uploader (Per-Channel Isolated Token — Zero Ban Risk!)
(content-factory/publisher/upload_youtube.py)
"""
from pathlib import Path
from typing import Dict, List


def upload_short(
    video_path: Path,
    title: str,
    description: str,
    tags: List[str],
    category_id: str,
    privacy_status: str,
    token_file: Path,
    made_for_kids: bool = False,
) -> Dict[str, str]:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    if not token_file.exists():
        raise FileNotFoundError(
            f"YouTube OAuth token missing: {token_file} — run publisher/auth_youtube.py first."
        )

    scopes = ["https://www.googleapis.com/auth/youtube.upload"]
    creds = Credentials.from_authorized_user_file(str(token_file), scopes)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        token_file.write_text(creds.to_json(), encoding="utf-8")

    youtube = build("youtube", "v3", credentials=creds)

    clean_title = title.strip()[:98]
    if "#shorts" not in clean_title.lower() and len(clean_title) <= 90:
        clean_title = f"{clean_title} #shorts"

    body = {
        "snippet": {
            "title": clean_title,
            "description": description.strip()[:4800],
            "tags": tags[:15],
            "categoryId": str(category_id),
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": bool(made_for_kids),
        },
    }

    media = MediaFileUpload(str(video_path), mimetype="video/mp4", chunksize=4 * 1024 * 1024, resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    response = None
    while response is None:
        _, response = request.next_chunk()

    vid_id = response.get("id", "")
    return {
        "platform": "youtube",
        "video_id": vid_id,
        "url": f"https://youtube.com/shorts/{vid_id}" if vid_id else "",
        "privacy": privacy_status,
    }
