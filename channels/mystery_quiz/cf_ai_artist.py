"""
Cloudflare Workers AI Automated 3D Documentary Art Director (100% Free Tier — 10,000 Neurons/day, Zero Card!)
(content-factory/channels/mystery_quiz/cf_ai_artist.py)

Fully automated 2-stage cloud art pipeline for ANY Turkish story in Channel 4 (Bilgi Arenası):
  Stage 1 — Art Director LLM (@cf/meta/llama-3.3-70b-instruct-fp8-fast):
    Reads the Turkish story (Phase 1 clues + Phase 2 reveal) and crafts 8 cohesive, single-art-style,
    ZERO-SPOILER (Phase 1) & dramatic (Phase 2) English 3D scene prompts with zero text/watermarks.
  Stage 2 — 3D Image Generator (@cf/black-forest-labs/flux-1-schnell):
    Renders all 8 widescreen 16:9 (1024x576) cinematic illustrations in ~25s and caches them into
    `assets/story_art/<story_id>/beat_00.jpg .. beat_08.jpg` for 60 FPS Ken Burns compositing!

Usage:
  # Set CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN in env (or config/.env)
  python channels/mystery_quiz/cf_ai_artist.py --story 3
"""
import argparse
import base64
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional

import cv2
import numpy as np
import requests

CHANNEL_DIR = Path(__file__).resolve().parent
FACTORY_DIR = CHANNEL_DIR.parent.parent
STORY_ART_ROOT = FACTORY_DIR / "assets" / "story_art"
ENV_FILE = FACTORY_DIR / "config" / ".env"

LLM_MODEL = "@cf/meta/llama-3.3-70b-instruct-fp8-fast"
IMG_MODEL = "@cf/black-forest-labs/flux-1-schnell"


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and v and k not in os.environ:
            os.environ[k] = v


def has_cf_creds() -> bool:
    _load_dotenv(ENV_FILE)
    return bool(os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip() and os.environ.get("CLOUDFLARE_API_TOKEN", "").strip())


def _cf_run(model: str, payload: dict, timeout: int = 90) -> dict:
    acct = os.environ["CLOUDFLARE_ACCOUNT_ID"].strip()
    tok = os.environ["CLOUDFLARE_API_TOKEN"].strip()
    url = f"https://api.cloudflare.com/client/v4/accounts/{acct}/ai/run/{model}"
    r = requests.post(
        url,
        headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"},
        json=payload,
        timeout=timeout,
    )
    data = r.json()
    if r.status_code != 200 or not data.get("success", False):
        raise RuntimeError(f"Cloudflare AI error ({model}, HTTP {r.status_code}): {str(data)[:350]}")
    return data["result"]


def craft_story_prompts(story: dict) -> Dict[int, str]:
    """Uses Cloudflare free Llama 3.3 70B to design 8 cohesive, spoiler-free English 3D scene prompts."""
    p1 = story["part1"]
    p2 = story["part2"]
    beats_summary = {
        "title": story["title"],
        "category": story["category"],
        "beat_00_hook_PHASE1_NO_SPOILER": p1["hook"],
        "beat_01_PHASE1_NO_SPOILER": f"{p1['beats'][0]['headline']} — {p1['beats'][0]['body']}",
        "beat_02_PHASE1_NO_SPOILER": f"{p1['beats'][1]['headline']} — {p1['beats'][1]['body']}",
        "beat_03_PHASE1_NO_SPOILER": f"{p1['beats'][2]['headline']} — {p1['beats'][2]['body']}",
        "question_asked_after_beat_03": p1["question"],
        "reveal_answer_ONLY_FOR_PHASE2": p2["reveal_title"],
        "beat_05_REVEAL_PHASE2": f"{p2['reveal_title']} — {p2['tts_reveal']}",
        "beat_06_PHASE2": f"{p2['beats'][0]['headline']} — {p2['beats'][0]['body']}",
        "beat_07_PHASE2": f"{p2['beats'][1]['headline']} — {p2['beats'][1]['body']}",
        "beat_08_PHASE2": f"{p2['beats'][2]['headline']} — {p2['beats'][2]['body']}",
    }

    sys_prompt = (
        "You are an elite National Geographic / Netflix 3D Documentary Art Director. "
        "Given a Turkish mystery/science story, output ONLY a valid JSON object with keys: "
        '"style_prefix", "0", "1", "2", "3", "5", "6", "7", "8".\n'
        "Rules:\n"
        "1. style_prefix: ONE cohesive dark cinematic 3D Unreal Engine 5 / Octane Render documentary visual style "
        "matching the story's world (e.g., moody alpine twilight 3D realism, bioluminescent deep-sea 3D, etc.).\n"
        "2. Prompts '0', '1', '2', '3' (Phase 1) MUST BE 100% SPOILER-FREE! NEVER depict or hint at the hidden reveal answer "
        "(e.g., if the reveal is hidden military cannons inside Swiss chalets, Phase 1 must ONLY show peaceful mysterious closed chalets, painted shutters, snowy Alps — ZERO cannons/bunkers!).\n"
        "3. Prompts '5', '6', '7', '8' (Phase 2) dramatically visualize the real reveal and each aftermath sentence literally and vividly.\n"
        "4. Every prompt must be vivid, concrete, 16:9 cinematic English (25-40 words), explicitly ending with "
        "'ultra detailed cinematic lighting, depth of field, no text, no letters, no numbers, no watermark'."
    )

    res = _cf_run(
        LLM_MODEL,
        {
            "messages": [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": json.dumps(beats_summary, ensure_ascii=False)},
            ],
            "max_tokens": 1100,
            "temperature": 0.4,
        },
        timeout=60,
    )
    raw_txt = res.get("response", "")
    if isinstance(raw_txt, dict):
        parsed = raw_txt
    else:
        m = re.search(r"\{.*\}", str(raw_txt), flags=re.DOTALL)
        if not m:
            raise ValueError(f"Llama did not return JSON: {str(raw_txt)[:250]}")
        parsed = json.loads(m.group(0))

    prefix = str(parsed.get("style_prefix", "Cinematic 3D documentary Unreal Engine 5 render, dramatic lighting")).strip()
    out: Dict[int, str] = {}
    for idx in (0, 1, 2, 3, 5, 6, 7, 8):
        p_txt = str(parsed.get(str(idx), "")).strip()
        if not p_txt:
            p_txt = f"Cinematic dark documentary scene illustrating {story['title']}"
        out[idx] = f"{prefix}. {p_txt}. Photorealistic 3D cinema frame, zero text, no words, no letters, no watermark."
    return out


def generate_flux_image(prompt: str, dest: Path, steps: int = 4) -> Path:
    res = _cf_run(
        IMG_MODEL,
        {"prompt": prompt, "steps": steps},
        timeout=90,
    )
    b64 = res.get("image")
    if not b64:
        raise RuntimeError(f"FLUX returned no image field: {list(res.keys())}")
    raw_bytes = base64.b64decode(b64)
    img = cv2.imdecode(np.frombuffer(raw_bytes, dtype=np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise RuntimeError("Failed to decode FLUX image bytes.")
    dest.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(dest), img, [int(cv2.IMWRITE_JPEG_QUALITY), 93])
    return dest


def generate_story_art(story: dict, force: bool = False) -> Path:
    """Generates all 8 bespoke 3D scenes for a story via Cloudflare Free Workers AI (Llama 3.3 + FLUX.1)."""
    _load_dotenv(ENV_FILE)
    sid = story["id"]
    out_dir = STORY_ART_ROOT / sid
    out_dir.mkdir(parents=True, exist_ok=True)

    needed = [i for i in (0, 1, 2, 3, 5, 6, 7, 8) if force or not (out_dir / f"beat_{i:02d}.jpg").exists()]
    if not needed:
        return out_dir

    print(f"[Cloudflare AI Artist] Designing 8 zero-spoiler 3D prompts for '{sid}' via Llama 3.3...")
    prompts = craft_story_prompts(story)
    (out_dir / "prompts_cf.json").write_text(json.dumps(prompts, indent=2, ensure_ascii=False), encoding="utf-8")

    for idx in needed:
        t0 = time.time()
        dest = out_dir / f"beat_{idx:02d}.jpg"
        print(f"[Cloudflare FLUX.1-schnell] Rendering beat_{idx:02d}...", flush=True)
        generate_flux_image(prompts[idx], dest)
        print(f"   -> saved {dest.name} ({time.time() - t0:.1f}s)", flush=True)
    return out_dir


def main() -> None:
    if str(CHANNEL_DIR) not in sys.path:
        sys.path.insert(0, str(CHANNEL_DIR))
    from mystery_bank import MYSTERY_BANK

    p = argparse.ArgumentParser(description="Generate 8 bespoke 3D scenes for a story using free Cloudflare Workers AI")
    p.add_argument("--story", type=int, required=True, help="1-indexed story number (1..50)")
    p.add_argument("--force", action="store_true", help="Overwrite existing story art")
    args = p.parse_args()

    st = MYSTERY_BANK[args.story - 1]
    out_dir = generate_story_art(st, force=args.force)
    print(f"DONE! 8 Cloudflare FLUX.1 3D scenes ready in: {out_dir}")


if __name__ == "__main__":
    main()
