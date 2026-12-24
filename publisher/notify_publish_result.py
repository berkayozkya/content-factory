"""Sends post-publish summary & updates the Telegram inline button to '✅ PAYLAŞILDI!'."""
import argparse
import os
from pathlib import Path
import requests


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--channel", required=True)
    p.add_argument("--log-file", required=True)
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

    requests.post(
        f"https://api.telegram.org/bot{tok}/sendMessage",
        json={"chat_id": cid, "text": f"🚀 *{args.channel}* paylaşım sonucu:\n\n{summary}", "parse_mode": "Markdown"},
        timeout=15,
    )


if __name__ == "__main__":
    main()
