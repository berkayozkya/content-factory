"""Sends post-publish summary & updates the Telegram inline button to '✅ PAYLAŞILDI!'."""
import argparse
import html
import json
import os
from pathlib import Path
import requests


def _extract_tiktok_caption(manifest_path: str, channel: str) -> str:
    if not manifest_path:
        return ""
    mp = Path(manifest_path)
    if not mp.exists():
        return ""
    try:
        data = json.loads(mp.read_text(encoding="utf-8"))
        target_ch = "kanal_1_fizik" if channel == "all" else channel
        for item in data.get("outputs", []):
            if item.get("brand_channel") == target_ch:
                title = (item.get("title") or "").strip()
                caption = (item.get("caption") or "").strip()
                parts = [p for p in (title, caption) if p]
                return "\n\n".join(parts)[:2000]
    except Exception:
        pass
    return ""


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--channel", required=True)
    p.add_argument("--log-file", required=True)
    p.add_argument("--manifest", default="")
    p.add_argument("--chat-id", default=os.environ.get("CHAT_ID", ""))
    p.add_argument("--msg-id", default=os.environ.get("MSG_ID", ""))
    args = p.parse_args()

    tok = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    cid = args.chat_id.strip()
    if not tok or not cid:
        return

    log_txt = Path(args.log_file).read_text(encoding="utf-8", errors="replace") if Path(args.log_file).exists() else ""
    lines = [ln for ln in log_txt.splitlines() if "OK]" in ln or "ERROR]" in ln or "SKIP DUPLICATE]" in ln]
    summary = "\n".join(lines) if lines else "İşlem tamamlandı (aktif bağlı platform bulunamadı)."

    if args.msg_id.strip().isdigit():
        requests.post(
            f"https://api.telegram.org/bot{tok}/editMessageReplyMarkup",
            json={
                "chat_id": cid,
                "message_id": int(args.msg_id.strip()),
                "reply_markup": {"inline_keyboard": [[{"text": "✅ PAYLAŞILDI!", "callback_data": "noop"}]]},
            },
            timeout=15,
        )

    hdr = "🚀 <b>Otomatik Paylaşım Tamamlandı!</b>" if args.channel == "all" else f"🚀 <b>{html.escape(args.channel)}</b> paylaşım sonucu:"
    msg = f"{hdr}\n\n{html.escape(summary)}"
    if "[TIKTOK DIRECT OK]" in log_txt:
        msg += "\n\n🎬 <b>TikTok (@kineticsimlab) doğrudan PUBLIC olarak otomatik yayınlandı!</b>"
    elif "[TIKTOK INBOX OK]" in log_txt:
        tt_copy = _extract_tiktok_caption(args.manifest, args.channel)
        if tt_copy:
            msg += (
                "\n\n📱 <b>TikTok taslağın bildirim kutuna düştü!</b>\n"
                "📋 <b>Açıklama + Hashtag (tek dokunuşla kopyala):</b>\n"
                f"<pre>{html.escape(tt_copy)}</pre>"
            )

    if "[YOUTUBE COMMENT OK]" in log_txt or "[INSTAGRAM COMMENT OK]" in log_txt:
        msg += "\n\n💬 <b>İlk etkileşim yorumları otomatik atıldı!</b>"

    requests.post(
        f"https://api.telegram.org/bot{tok}/sendMessage",
        json={"chat_id": cid, "text": msg, "parse_mode": "HTML"},
        timeout=15,
    )


if __name__ == "__main__":
    main()
