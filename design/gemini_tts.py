"""
Gemini 3.8 Flash TTS Bridge (Current Interactions API v1beta — Zero-Card Free Tier + Edge-TTS Safe Fallback)
(content-factory/design/gemini_tts.py)

Uses current `google-genai` SDK (`client.interactions.create` on `v1beta`) with:
  - Primary model  : `gemini-3.8-flash-lite-tts` (fast, highest quota)
  - Fallback model : `gemini-3.8-flash-tts` (expressive storytelling)
  - Gracefully returns None if `GEMINI_API_KEY` is missing or daily quota is reached so callers
    fall back seamlessly to Edge-TTS with zero pipeline interruption!
"""
import base64
import os
from pathlib import Path
from typing import Optional

import requests

FACTORY_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = FACTORY_DIR / "config" / ".env"

TTS_MODELS = ("gemini-3.8-flash-lite-tts", "gemini-3.8-flash-tts")

# Expressive documentary & conversational prebuilt voices
VOICE_PROFILES = {
    "ahmet": {
        "voice": "Orus",
        "style": "Warm, deep, authoritative native Istanbul Turkish documentary narrator, natural brisk storytelling pace",
    },
    "emel": {
        "voice": "Kore",
        "style": "Clear, engaging, natural native Istanbul Turkish documentary narrator, warm conversational rhythm",
    },
    "brian": {
        "voice": "Puck",
        "style": "Friendly, clear, natural American English teacher, crisp pronunciation and upbeat pace",
    },
    "ava": {
        "voice": "Aoede",
        "style": "Warm, articulate, natural American English teacher, clear friendly tone",
    },
}


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip().lstrip("\ufeff")
        v = v.strip().strip('"').strip("'")
        if k and v and k not in os.environ:
            os.environ[k] = v


def get_gemini_api_key() -> str:
    _load_dotenv(ENV_FILE)
    return (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip()


def has_gemini_tts() -> bool:
    return bool(get_gemini_api_key())


def synthesize_gemini_wav(
    text: str,
    wav_out: Path,
    voice_key: str = "ahmet",
    style_override: Optional[str] = None,
) -> Optional[Path]:
    """
    Synthesizes speech to `wav_out` via Gemini 3.8 TTS (Interactions API v1beta).
    Returns `wav_out` on success, or None if unavailable / quota-limited so caller falls back cleanly.
    """
    api_key = get_gemini_api_key()
    if not api_key:
        return None

    prof = VOICE_PROFILES.get(voice_key, VOICE_PROFILES["ahmet"])
    voice_name = prof["voice"]
    style_txt = style_override or prof["style"]

    payload_input = [{
        "type": "user_input",
        "content": [{
            "type": "text",
            "text": text,
            "annotations": [{
                "type": "speech_metadata",
                "style": style_txt,
            }],
        }],
    }]
    gen_cfg = {"speech_config": [{"voice": voice_name}]}
    resp_fmt = {"type": "audio"}

    # Try current official google-genai SDK first; fall back to direct v1beta REST if SDK < 2.25
    sdk_client = None
    try:
        from google import genai
        sdk_client = genai.Client(api_key=api_key, http_options={"api_version": "v1beta"})
    except Exception:
        sdk_client = None

    for model_name in TTS_MODELS:
        try:
            audio_b64 = None
            if sdk_client is not None and hasattr(sdk_client, "interactions"):
                interaction = sdk_client.interactions.create(
                    model=model_name,
                    input=payload_input,
                    response_format=resp_fmt,
                    generation_config=gen_cfg,
                )
                if getattr(interaction, "output_audio", None) and interaction.output_audio.data:
                    audio_b64 = interaction.output_audio.data
            else:
                r = requests.post(
                    "https://generativelanguage.googleapis.com/v1beta/interactions",
                    headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
                    json={
                        "model": model_name,
                        "input": payload_input,
                        "response_format": resp_fmt,
                        "generation_config": gen_cfg,
                    },
                    timeout=60,
                )
                if r.status_code != 200:
                    raise RuntimeError(f"HTTP {r.status_code}: {r.text[:180]}")
                j = r.json()
                for st in reversed(j.get("steps") or []):
                    if st.get("type") == "model_output":
                        for it in reversed(st.get("content") or []):
                            if it.get("type") == "audio" and it.get("data"):
                                audio_b64 = it["data"]
                                break
                    if audio_b64:
                        break

            if audio_b64:
                raw_bytes = base64.b64decode(audio_b64)
                if len(raw_bytes) > 1000:
                    wav_out.parent.mkdir(parents=True, exist_ok=True)
                    wav_out.write_bytes(raw_bytes)
                    return wav_out
        except Exception as exc:
            print(f"  [Gemini TTS {model_name}] fallback notice: {type(exc).__name__}: {str(exc)[:140]}")
            continue

    return None
