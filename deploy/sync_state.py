"""
Tiny Cloud State Persistence Bridge for GitHub Actions
(content-factory/deploy/sync_state.py)

Keeps only ~5 KB of episode/story/publish history JSON inside `state/` so ephemeral
GitHub Actions runners NEVER repeat the same story, English card, World Bank race,
or upload the same video twice — while the repo stays ~5 MB forever!

Usage:
  python deploy/sync_state.py --restore   # Before daily_factory.py runs
  python deploy/sync_state.py --save      # After daily_factory.py + publish finish
"""
import argparse
import shutil
from pathlib import Path

FACTORY_DIR = Path(__file__).resolve().parent.parent
STATE_DIR = FACTORY_DIR / "state"
STATE_DIR.mkdir(parents=True, exist_ok=True)

# (repo_state_filename, live_runtime_relative_path)
STATE_FILES = [
    ("factory_rotation.json", "work/factory_rotation.json"),
    ("physics_pro_history.json", "work/physics_pro/physics_pro_history.json"),
    ("bar_race_history.json", "work/bar_race_pro/bar_race_history.json"),
    ("vs_card_history.json", "work/bar_race_pro/vs_card_history.json"),
    ("english_pro_history.json", "work/english_pro/english_pro_history.json"),
    ("mystery_state.json", "work/mystery_quiz/mystery_state.json"),
    ("published_history.json", "output/logs/published_history.json"),
]


def restore_state() -> None:
    restored = 0
    for repo_name, live_rel in STATE_FILES:
        src = STATE_DIR / repo_name
        dst = FACTORY_DIR / live_rel
        if src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            restored += 1
    print(f"[State Sync] Restored {restored} state file(s) from state/.")


def save_state() -> None:
    saved = 0
    for repo_name, live_rel in STATE_FILES:
        src = FACTORY_DIR / live_rel
        dst = STATE_DIR / repo_name
        if src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            saved += 1
    print(f"[State Sync] Saved {saved} state file(s) into state/ (~5 KB).")


def main() -> None:
    p = argparse.ArgumentParser()
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--restore", action="store_true")
    g.add_argument("--save", action="store_true")
    args = p.parse_args()
    if args.restore:
        restore_state()
    else:
        save_state()


if __name__ == "__main__":
    main()
