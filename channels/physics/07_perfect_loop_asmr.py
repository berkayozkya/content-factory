"""
Physics Format #7 (PRO Viral ASMR Suite): 8.0-Second Mathematical Seamless Perpetual-Motion Loops!
(content-factory/channels/physics/07_perfect_loop_asmr.py)

Inspired by 143M-view @TreeDPlayground seamless loop Shorts (Option A: ZERO text on screen, pure hypnotic ASMR!):
  - Exact mathematical periodicity: Frame N == Frame 0 to 1e-12 precision + wrap-around seamless audio (zero seam!)
  - 5 Distinct Hypnotic Loop Patterns (auto-rotating):
      1) orbital_rings     : 14 phase-locked glowing orbs on concentric crystalline tracks (Crystal Kalimba)
      2) pendulum_wave     : 18 suspended luminous pendulums forming waves, helices & straight-line alignments (Wooden Marimba)
      3) polygon_vortex    : 14 nested counter-rotating geometric hexagons with gliding perimeter orbs (Glass Harp)
      4) dna_helix         : Depth-sorted 3D vertical double-helix with luminous energy rungs & traveling pulse (Soft Felt Piano)
      5) studio_wood_track : Warm sunlit cream/walnut 3D infinity-loop track with gleaming steel/gold marbles (Wood-Metal ASMR)
"""
import argparse
import colorsys
import math
from typing import List, Tuple

import cv2
import numpy as np

from physics_core import (
    FPS,
    H,
    OUTPUT_DIR,
    SR,
    W,
    WORK_DIR,
    apply_fast_bloom,
    build_theme_backdrop,
    next_episode,
    open_nvenc_pipe,
    write_video_meta,
    write_wav_and_mux,
)

ALL_PATTERNS = [
    "orbital_rings",
    "pendulum_wave",
    "polygon_vortex",
    "dna_helix",
    "studio_wood_track",
]

# Lush extended C-major / D-major pentatonic frequencies (Hz)
PENTATONIC = [
    261.63, 293.66, 329.63, 392.00, 440.00,
    523.25, 587.33, 659.25, 783.99, 880.00,
    1046.50, 1174.66, 1318.51, 1567.98, 1760.00, 2093.00,
]

PATTERN_META = {
    "orbital_rings": {
        "title": "Oddly Satisfying 8s Orbital Loop — Wait for the Alignment #shorts",
        "caption": "Did you catch where the loop restarted? Watch with sound on!\n\n#shorts #satisfying #asmr #oddlysatisfying #loop",
        "inst": "kalimba",
    },
    "pendulum_wave": {
        "title": "18-Pendulum Polyrhythm Wave — Pure Hypnotic ASMR Loop #shorts",
        "caption": "Watch chaos snap into a straight line and back again — seamless loop!\n\n#shorts #satisfying #pendulum #asmr #oddlysatisfying",
        "inst": "marimba",
    },
    "polygon_vortex": {
        "title": "14 Nested Rotating Hexagons — Satisfying Geometry Loop #shorts",
        "caption": "Pure geometric harmony with glass harp ASMR — how many loops did you watch?\n\n#shorts #satisfying #geometry #asmr #oddlysatisfying",
        "inst": "glass_harp",
    },
    "dna_helix": {
        "title": "3D Harmonic Helix Wave — Soft Piano ASMR Perfect Loop #shorts",
        "caption": "Turn up the sound and relax — mathematically seamless 60 FPS loop!\n\n#shorts #satisfying #asmr #relaxing #oddlysatisfying",
        "inst": "felt_piano",
    },
    "studio_wood_track": {
        "title": "Steel Marbles on a Wooden Infinity Track — Pure ASMR Loop #shorts",
        "caption": "Precision clockwork crossings on walnut & brass — zero collisions, endless loop!\n\n#shorts #marblerun #asmr #satisfying #oddlysatisfying",
        "inst": "wood_metal",
    },
}


# ---------------------------------------------------------------------------
# 5 Studio ASMR Acoustic Instruments (Seamless Wrap-Around Mixing!)
# ---------------------------------------------------------------------------

def synth_asmr_note(inst: str, freq: float) -> np.ndarray:
    if inst == "marimba":
        dur = 0.58
        n = int(dur * SR)
        t = np.linspace(0, dur, n, endpoint=False)
        env = (1.0 - np.exp(-t * 420.0)) * np.exp(-t * 7.8)
        knock = np.sin(2 * np.pi * (freq * 3.98) * t) * np.exp(-t * 48.0) * 0.28
        body = (0.78 * np.sin(2 * np.pi * freq * t) + 0.18 * np.sin(2 * np.pi * (freq * 2.0) * t)) * env
        return (body + knock) * 0.44

    if inst == "glass_harp":
        dur = 0.85
        n = int(dur * SR)
        t = np.linspace(0, dur, n, endpoint=False)
        env = (1.0 - np.exp(-t * 28.0)) * np.exp(-t * 3.8)
        vib = 1.0 + 0.0025 * np.sin(2 * np.pi * 5.2 * t)
        s = (
            0.70 * np.sin(2 * np.pi * freq * vib * t)
            + 0.22 * np.sin(2 * np.pi * (freq * 2.0) * t)
            + 0.08 * np.sin(2 * np.pi * (freq * 3.0) * t)
        )
        return s * env * 0.34

    if inst == "felt_piano":
        dur = 0.92
        n = int(dur * SR)
        t = np.linspace(0, dur, n, endpoint=False)
        env = (1.0 - np.exp(-t * 140.0)) * np.exp(-t * 3.6)
        s = (
            0.66 * np.sin(2 * np.pi * freq * t)
            + 0.24 * np.sin(2 * np.pi * (freq * 2.0) * t) * np.exp(-t * 2.2)
            + 0.10 * np.sin(2 * np.pi * (freq * 3.0) * t) * np.exp(-t * 5.0)
        )
        return s * env * 0.38

    if inst == "wood_metal":
        dur = 0.42
        n = int(dur * SR)
        t = np.linspace(0, dur, n, endpoint=False)
        # Crisp tactile steel-ball click + warm walnut marimba wood resonance!
        click = np.sin(2 * np.pi * (freq * 4.5) * t) * np.exp(-t * 140.0) * 0.35
        wood = (0.76 * np.sin(2 * np.pi * freq * t) + 0.24 * np.sin(2 * np.pi * (freq * 2.75) * t) * np.exp(-t * 24.0))
        env = (1.0 - np.exp(-t * 520.0)) * np.exp(-t * 10.5)
        return (wood * env + click) * 0.45

    # Default: crystal kalimba thumb-piano
    dur = 0.65
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    env = (1.0 - np.exp(-t * 360.0)) * np.exp(-t * 6.5)
    tine = (
        0.72 * np.sin(2 * np.pi * freq * t)
        + 0.20 * np.sin(2 * np.pi * (freq * 2.92) * t) * np.exp(-t * 20.0)
        + 0.08 * np.sin(2 * np.pi * (freq * 5.4) * t) * np.exp(-t * 38.0)
    )
    return tine * env * 0.40


def mix_seamless_audio(duration: float, inst: str, events: List[Tuple[float, float]]) -> np.ndarray:
    """Wrap-around circular audio buffer so reverb tails at t=duration seamlessly loop into t=0.0!"""
    n_tot = int(round(duration * SR))
    buf = np.zeros(n_tot, dtype=np.float64)
    # Soft warm harmonic drone pad (exact integer Hz cycles so pad itself loops seamlessly!)
    t_arr = np.linspace(0.0, duration, n_tot, endpoint=False)
    base_f = round(130.81 * duration) / duration
    fifth_f = round(196.00 * duration) / duration
    pad_gain = 0.045 if inst != "wood_metal" else 0.025
    buf += (0.65 * np.sin(2 * np.pi * base_f * t_arr) + 0.35 * np.sin(2 * np.pi * fifth_f * t_arr)) * pad_gain

    clip_cache = {}
    for ev_t, freq in events:
        fk = round(freq, 2)
        if fk not in clip_cache:
            clip_cache[fk] = synth_asmr_note(inst, freq)
        clip = clip_cache[fk]
        s0 = int(round((ev_t % duration) * SR)) % n_tot
        L = len(clip)
        if s0 + L <= n_tot:
            buf[s0 : s0 + L] += clip
        else:
            first = n_tot - s0
            buf[s0:] += clip[:first]
            buf[: L - first] += clip[first:]

    peak = float(np.max(np.abs(buf))) + 1e-9
    return (buf / peak) * 0.86


# ---------------------------------------------------------------------------
# Pattern 1: Orbital Rings (Crystalline Concentric Tracks + Comet Trails)
# ---------------------------------------------------------------------------

def render_orbital_rings(proc, duration: float, n_frames: int, theme: str, ep: int, seed: int) -> List[Tuple[float, float]]:
    n_orbs = 14
    cx, cy = W // 2, 770
    r_min, r_max = 88.0, 412.0
    bg_base = build_theme_backdrop(theme, seed=seed)
    for i in range(n_orbs):
        frac = i / float(n_orbs - 1)
        ri = int(r_min + frac * (r_max - r_min))
        cv2.circle(bg_base, (cx, cy), ri, (42, 48, 66) if theme != "cyber" else (24, 58, 44), 2, cv2.LINE_AA)
    cv2.line(bg_base, (cx, cy - int(r_max) - 24), (cx, cy + int(r_max) + 24), (76, 92, 128), 2, cv2.LINE_AA)

    base_cycles = 3 + (ep % 2)
    orbs = []
    for i in range(n_orbs):
        frac = i / float(n_orbs - 1)
        hue = (0.52 + frac * 0.48) % 1.0 if theme != "cyber" else (0.28 + frac * 0.42) % 1.0
        rf, gf, bf = colorsys.hsv_to_rgb(hue, 0.88, 1.0)
        orbs.append({
            "r": r_min + frac * (r_max - r_min),
            "cycles": base_cycles + i,
            "bgr": (int(bf * 255), int(gf * 255), int(rf * 255)),
            "freq": PENTATONIC[i % len(PENTATONIC)],
        })

    events = []
    for o in orbs:
        for k in range(o["cycles"]):
            events.append(((k / float(o["cycles"])) * duration, o["freq"]))

    for f_i in range(n_frames):
        u = f_i / float(n_frames)
        frame = bg_base.copy()
        pts = []
        for o in orbs:
            ang = -math.pi * 0.5 + 2.0 * math.pi * o["cycles"] * u
            pts.append((int(cx + math.cos(ang) * o["r"]), int(cy + math.sin(ang) * o["r"])))
        for i in range(len(pts) - 1):
            cv2.line(frame, pts[i], pts[i + 1], (98, 122, 162), 2, cv2.LINE_AA)

        for o in orbs:
            for ti in range(14, 0, -1):
                u_prev = (u - ti * 0.0026) % 1.0
                ang_p = -math.pi * 0.5 + 2.0 * math.pi * o["cycles"] * u_prev
                px = int(cx + math.cos(ang_p) * o["r"])
                py = int(cy + math.sin(ang_p) * o["r"])
                al = (1.0 - ti / 15.0) ** 1.5
                cv2.circle(frame, (px, py), max(3, int(13 * al)), tuple(int(c * al * 0.78) for c in o["bgr"]), -1, cv2.LINE_AA)

            ang = -math.pi * 0.5 + 2.0 * math.pi * o["cycles"] * u
            ox, oy = int(cx + math.cos(ang) * o["r"]), int(cy + math.sin(ang) * o["r"])
            phase = (o["cycles"] * u) % 1.0
            dist_apex = min(phase, 1.0 - phase)
            glow = max(0.0, 1.0 - dist_apex * 16.0)
            rad = int(15 + glow * 7)
            if glow > 0.05:
                cv2.circle(frame, (ox, oy), rad + 12, tuple(int(c * glow * 0.65) for c in o["bgr"]), -1, cv2.LINE_AA)
            cv2.circle(frame, (ox, oy), rad, o["bgr"], -1, cv2.LINE_AA)
            cv2.circle(frame, (ox, oy), rad, (255, 255, 255), 3, cv2.LINE_AA)
            cv2.circle(frame, (ox - 4, oy - 4), max(2, rad // 4), (255, 255, 255), -1, cv2.LINE_AA)

        frame = apply_fast_bloom(frame, strength=0.48)
        proc.stdin.write(frame.tobytes())
    return events


# ---------------------------------------------------------------------------
# Pattern 2: Polyrhythmic Pendulum Wave (18 Luminous Suspended Pendulums)
# ---------------------------------------------------------------------------

def render_pendulum_wave(proc, duration: float, n_frames: int, theme: str, ep: int, seed: int) -> List[Tuple[float, float]]:
    n_bobs = 18
    cx = W // 2
    y_top, y_bot = 290, 1250
    amp_x = 372.0
    bg_base = build_theme_backdrop(theme, seed=seed + 17)

    # Subtle glowing center alignment line + horizontal rail tracks
    cv2.line(bg_base, (cx, y_top - 40), (cx, y_bot + 40), (62, 86, 120), 2, cv2.LINE_AA)
    ys = [int(y_top + (i / float(n_bobs - 1)) * (y_bot - y_top)) for i in range(n_bobs)]
    for y in ys:
        cv2.line(bg_base, (int(cx - amp_x), y), (int(cx + amp_x), y), (30, 38, 56), 2, cv2.LINE_AA)
        cv2.circle(bg_base, (int(cx - amp_x), y), 4, (58, 72, 98), -1, cv2.LINE_AA)
        cv2.circle(bg_base, (int(cx + amp_x), y), 4, (58, 72, 98), -1, cv2.LINE_AA)

    bobs = []
    for i in range(n_bobs):
        frac = i / float(n_bobs - 1)
        hue = (0.04 + frac * 0.56) % 1.0  # Warm gold -> emerald -> cyan -> indigo wave!
        rf, gf, bf = colorsys.hsv_to_rgb(hue, 0.86, 1.0)
        bobs.append({
            "y": ys[i],
            "cycles": (4 if ep % 2 == 1 else 5) + i,  # Strictly distinct integer oscillations -> silky unbroken snake wave!
            "bgr": (int(bf * 255), int(gf * 255), int(rf * 255)),
            "freq": PENTATONIC[i % len(PENTATONIC)],
        })

    # Trigger warm wooden marimba whenever a bob crosses center x=cx (phase = 0 or 0.5) — keep musical density crisp!
    events = []
    for i, b in enumerate(bobs):
        if i % 2 == 0:
            for k in range(b["cycles"]):
                events.append(((k / float(b["cycles"])) * duration, b["freq"]))

    for f_i in range(n_frames):
        u = f_i / float(n_frames)
        frame = bg_base.copy()

        pts = []
        for b in bobs:
            # sin(2*pi*cycles*u): at u=0 and u=0.5 EVERY pendulum aligns on center line!
            x = cx + math.sin(2.0 * math.pi * b["cycles"] * u) * amp_x
            pts.append((int(x), b["y"]))

        # Luminous wave-ribbon connector between consecutive bobs
        for i in range(len(pts) - 1):
            c_mid = tuple(int((bobs[i]["bgr"][k] + bobs[i + 1]["bgr"][k]) * 0.36) for k in range(3))
            cv2.line(frame, pts[i], pts[i + 1], c_mid, 3, cv2.LINE_AA)

        # Analytical trails + glowing crystal bobs
        for i, b in enumerate(bobs):
            for ti in range(10, 0, -1):
                up = (u - ti * 0.0022) % 1.0
                xp = int(cx + math.sin(2.0 * math.pi * b["cycles"] * up) * amp_x)
                al = (1.0 - ti / 11.0) ** 1.6
                cv2.circle(frame, (xp, b["y"]), max(3, int(13 * al)), tuple(int(c * al * 0.65) for c in b["bgr"]), -1, cv2.LINE_AA)

            ox, oy = pts[i]
            # Center-crossing apex glow
            center_closeness = max(0.0, 1.0 - abs(ox - cx) / 52.0)
            rad = int(17 + center_closeness * 6)
            if center_closeness > 0.1:
                cv2.circle(frame, (ox, oy), rad + 13, tuple(int(c * center_closeness * 0.55) for c in b["bgr"]), -1, cv2.LINE_AA)
            cv2.circle(frame, (ox, oy), rad, b["bgr"], -1, cv2.LINE_AA)
            cv2.circle(frame, (ox, oy), rad, (255, 255, 255), 3, cv2.LINE_AA)
            cv2.circle(frame, (ox - 5, oy - 5), 5, (255, 255, 255), -1, cv2.LINE_AA)

        frame = apply_fast_bloom(frame, strength=0.45)
        proc.stdin.write(frame.tobytes())
    return events


# ---------------------------------------------------------------------------
# Pattern 3: Nested Rotating Polygon Vortex (14 Hexagons + Glass Harp ASMR)
# ---------------------------------------------------------------------------

def _poly_vertices(cx: float, cy: float, r: float, sides: int, rot_rad: float) -> np.ndarray:
    pts = []
    for k in range(sides):
        a = rot_rad + (2.0 * math.pi * k) / sides
        pts.append([int(cx + math.cos(a) * r), int(cy + math.sin(a) * r)])
    return np.array(pts, dtype=np.int32)


def _point_on_poly(cx: float, cy: float, r: float, sides: int, rot_rad: float, s_frac: float) -> Tuple[int, int]:
    pos = (s_frac % 1.0) * sides
    idx = int(pos) % sides
    t = pos - int(pos)
    a0 = rot_rad + (2.0 * math.pi * idx) / sides
    a1 = rot_rad + (2.0 * math.pi * ((idx + 1) % sides)) / sides
    x0, y0 = cx + math.cos(a0) * r, cy + math.sin(a0) * r
    x1, y1 = cx + math.cos(a1) * r, cy + math.sin(a1) * r
    return int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t)


def render_polygon_vortex(proc, duration: float, n_frames: int, theme: str, ep: int, seed: int) -> List[Tuple[float, float]]:
    n_rings = 14
    sides = 6 if (ep % 2 == 0) else 4  # Alternate Hexagons & Squares!
    cx, cy = W // 2, 770
    r_min, r_max = 82.0, 418.0
    bg_base = build_theme_backdrop("obsidian", seed=seed + 31)

    rings = []
    for i in range(n_rings):
        frac = i / float(n_rings - 1)
        hue = (0.55 + frac * 0.35) % 1.0  # Electric cyan -> royal blue -> neon violet -> magenta
        rf, gf, bf = colorsys.hsv_to_rgb(hue, 0.85, 1.0)
        # Integer rotations per 8s loop -> exact geometric snap at u=0.0, 0.5, 1.0!
        rot_cycles = (1 + i // 3) * (1 if i % 2 == 0 else -1)
        bead_cycles = 2 + (i % 5)
        rings.append({
            "r": r_min + frac * (r_max - r_min),
            "rot_c": rot_cycles,
            "bead_c": bead_cycles,
            "bgr": (int(bf * 255), int(gf * 255), int(rf * 255)),
            "freq": PENTATONIC[i % len(PENTATONIC)],
        })

    # Glass harp shimmer chord pulses on major geometric alignment beats!
    events = []
    for beat in range(16):
        t_b = (beat / 16.0) * duration
        events.append((t_b, PENTATONIC[(beat * 2) % 12]))
        if beat % 4 == 0:
            events.append((t_b + 0.04, PENTATONIC[(beat * 2 + 4) % 14]))

    for f_i in range(n_frames):
        u = f_i / float(n_frames)
        frame = bg_base.copy()
        for rg in rings:
            rot = -math.pi * 0.5 + 2.0 * math.pi * rg["rot_c"] * u
            poly = _poly_vertices(cx, cy, rg["r"], sides, rot)
            dim_bgr = tuple(int(c * 0.52) for c in rg["bgr"])
            cv2.polylines(frame, [poly], True, dim_bgr, 3, cv2.LINE_AA)
            # Highlight vertices
            for vx, vy in poly:
                cv2.circle(frame, (int(vx), int(vy)), 4, rg["bgr"], -1, cv2.LINE_AA)
            # 2 opposing luminous beads gliding smoothly along polygon perimeter
            for b_off in (0.0, 0.5):
                for ti in range(8, 0, -1):
                    up = (u - ti * 0.0025) % 1.0
                    rot_p = -math.pi * 0.5 + 2.0 * math.pi * rg["rot_c"] * up
                    px, py = _point_on_poly(cx, cy, rg["r"], sides, rot_p, rg["bead_c"] * up + b_off)
                    al = (1.0 - ti / 9.0) ** 1.5
                    cv2.circle(frame, (px, py), max(2, int(9 * al)), tuple(int(c * al * 0.72) for c in rg["bgr"]), -1, cv2.LINE_AA)
                bx, by = _point_on_poly(cx, cy, rg["r"], sides, rot, rg["bead_c"] * u + b_off)
                cv2.circle(frame, (bx, by), 11, rg["bgr"], -1, cv2.LINE_AA)
                cv2.circle(frame, (bx, by), 11, (255, 255, 255), 2, cv2.LINE_AA)

        frame = apply_fast_bloom(frame, strength=0.50)
        proc.stdin.write(frame.tobytes())
    return events


# ---------------------------------------------------------------------------
# Pattern 4: 3D Vertical DNA Double-Helix Harmonic Wave (Soft Felt Piano)
# ---------------------------------------------------------------------------

def render_dna_helix(proc, duration: float, n_frames: int, theme: str, ep: int, seed: int) -> List[Tuple[float, float]]:
    n_pairs = 22
    cx = W // 2
    y_top, y_bot = 270, 1265
    amp_x = 295.0
    bg_base = build_theme_backdrop("obsidian", seed=seed + 53)

    # Subtle vertical axis glow
    cv2.line(bg_base, (cx, y_top - 30), (cx, y_bot + 30), (36, 46, 72), 2, cv2.LINE_AA)

    events = []
    # Lush ascending-descending felt piano arpeggio perfectly synchronized to 2 seamless helix turns!
    arp_notes = [0, 2, 4, 6, 7, 9, 11, 13, 11, 9, 7, 6, 4, 2, 4, 7]
    for k, ni in enumerate(arp_notes):
        events.append(((k / float(len(arp_notes))) * duration, PENTATONIC[ni]))

    for f_i in range(n_frames):
        u = f_i / float(n_frames)
        frame = bg_base.copy()
        # Exact 2 full 360-degree rotations + upward traveling energy pulse (2 cycles -> 100% seamless!)
        rot_global = 2.0 * math.pi * 2.0 * u
        pulse_pos = (u * 2.0) % 1.0  # travels cleanly bottom -> top twice per loop

        draw_items = []
        strand_a, strand_b = [], []
        for i in range(n_pairs):
            frac = i / float(n_pairs - 1)
            y = int(y_top + frac * (y_bot - y_top))
            phi = frac * 2.0 * math.pi * 1.5 + rot_global
            # Traveling energy pulse boost
            d_p = min(abs((1.0 - frac) - pulse_pos), 1.0 - abs((1.0 - frac) - pulse_pos))
            boost = max(0.0, 1.0 - d_p * 7.5)

            xa = cx + math.sin(phi) * amp_x
            za = math.cos(phi)  # -1 (back) .. +1 (front)
            xb = cx + math.sin(phi + math.pi) * amp_x
            zb = math.cos(phi + math.pi)

            strand_a.append((int(xa), y))
            strand_b.append((int(xb), y))

            # Glowing base-pair rung connecting strand A & B
            rung_col = (int(95 + 140 * boost), int(155 + 90 * boost), int(245))
            cv2.line(frame, (int(xa), y), (int(xb), y), rung_col, 3 + int(boost * 4), cv2.LINE_AA)

            # Queue depth-sorted 3D spheres
            h_a = (0.50 + frac * 0.14) % 1.0  # Luminous cyan -> sapphire
            h_b = (0.86 + frac * 0.12) % 1.0  # Magenta -> coral gold
            ra, ga, ba = colorsys.hsv_to_rgb(h_a, 0.85, 0.65 + 0.35 * (za * 0.5 + 0.5))
            rb, gb, bb = colorsys.hsv_to_rgb(h_b, 0.85, 0.65 + 0.35 * (zb * 0.5 + 0.5))
            draw_items.append((za, int(xa), y, int(13 + 9 * (za * 0.5 + 0.5) + boost * 5), (int(ba * 255), int(ga * 255), int(ra * 255)), boost))
            draw_items.append((zb, int(xb), y, int(13 + 9 * (zb * 0.5 + 0.5) + boost * 5), (int(bb * 255), int(gb * 255), int(rb * 255)), boost))

        # Draw sleek glowing backbone curves
        for i in range(n_pairs - 1):
            cv2.line(frame, strand_a[i], strand_a[i + 1], (175, 130, 50), 3, cv2.LINE_AA)
            cv2.line(frame, strand_b[i], strand_b[i + 1], (155, 65, 195), 3, cv2.LINE_AA)

        # Painter's algorithm (back -> front) for realistic 3D depth!
        draw_items.sort(key=lambda it: it[0])
        for z, ox, oy, rad, bgr, boost in draw_items:
            if boost > 0.15:
                cv2.circle(frame, (ox, oy), rad + 10, tuple(int(c * boost * 0.55) for c in bgr), -1, cv2.LINE_AA)
            cv2.circle(frame, (ox, oy), rad, bgr, -1, cv2.LINE_AA)
            cv2.circle(frame, (ox, oy), rad, (255, 255, 255), 2, cv2.LINE_AA)
            cv2.circle(frame, (ox - rad // 3, oy - rad // 3), max(2, rad // 4), (255, 255, 255), -1, cv2.LINE_AA)

        frame = apply_fast_bloom(frame, strength=0.46)
        proc.stdin.write(frame.tobytes())
    return events


# ---------------------------------------------------------------------------
# Pattern 5: 3D Warm Studio Wood & Brass Infinity Track (143M @TreeDPlayground Vibe!)
# ---------------------------------------------------------------------------

def _track_point(t_rad: float, cx: float, cy: float, rx: float, ry: float, mode: int) -> Tuple[float, float]:
    """Smooth Lissajous / figure-8 infinity circuit (2*pi periodic -> 100% seamless!)."""
    if mode == 0:
        # Classic vertical double-loop infinity circuit (2:1 Lissajous with crossover at center!)
        x = cx + math.sin(2.0 * t_rad) * rx
        y = cy + math.sin(t_rad) * ry
    else:
        # 3-lobe vertical clover / pretzel wooden railway!
        x = cx + math.sin(3.0 * t_rad) * rx
        y = cy + math.sin(2.0 * t_rad) * ry
    return x, y


def _draw_metallic_marble(frame: np.ndarray, ox: int, oy: int, r: int, style: str) -> None:
    """Renders a realistic 3D studio-lit steel / brass / rose-gold marble with soft floor shadow."""
    # Soft directional contact shadow on wood track
    cv2.circle(frame, (ox + 7, oy + 9), r, (105, 86, 66), -1, cv2.LINE_AA)
    if style == "steel":
        c_dark, c_mid, c_hi = (92, 98, 108), (186, 194, 206), (248, 250, 255)
    elif style == "gold":
        c_dark, c_mid, c_hi = (52, 128, 186), (92, 194, 242), (218, 245, 255)
    else:  # copper / rose-gold
        c_dark, c_mid, c_hi = (72, 96, 178), (126, 158, 232), (230, 240, 255)
    cv2.circle(frame, (ox, oy), r, c_dark, -1, cv2.LINE_AA)
    cv2.circle(frame, (ox - 2, oy - 2), int(r * 0.86), c_mid, -1, cv2.LINE_AA)
    cv2.circle(frame, (ox - r // 3, oy - r // 3), max(4, int(r * 0.34)), c_hi, -1, cv2.LINE_AA)
    cv2.circle(frame, (ox, oy), r, (64, 54, 44), 2, cv2.LINE_AA)


def render_studio_wood_track(proc, duration: float, n_frames: int, theme: str, ep: int, seed: int) -> List[Tuple[float, float]]:
    """Warm sunlit cream & carved walnut-wood infinity track with gleaming 3D steel & brass marbles!"""
    cx, cy = W // 2, 775
    rx, ry = 345.0, 445.0
    mode = ep % 2

    # Warm sunlit studio cream canvas with soft radial studio light + subtle paper grain
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dist_n = np.hypot((xx - cx) / 760.0, (yy - cy) / 1020.0)
    vig = np.clip(1.0 - 0.16 * (dist_n ** 2), 0.78, 1.0)
    rng = np.random.default_rng(seed + 71)
    grain = rng.normal(0.0, 1.6, (H, W, 1)).astype(np.float32)
    # BGR warm sunlit cream (#F6F1E7)
    base_f = np.empty((H, W, 3), dtype=np.float32)
    base_f[:, :, 0] = 231.0 * vig
    base_f[:, :, 1] = 241.0 * vig
    base_f[:, :, 2] = 247.0 * vig
    bg_base = np.clip(base_f + grain, 0, 255).astype(np.uint8)

    # Pre-sample smooth sculpted 3D wooden track polyline (480 segments)
    n_seg = 480
    pts_f = [_track_point((2.0 * math.pi * k) / n_seg, cx, cy, rx, ry, mode) for k in range(n_seg)]
    poly = np.array([[int(px), int(py)] for px, py in pts_f], dtype=np.int32)
    poly_sh = np.array([[int(px) + 12, int(py) + 16] for px, py in pts_f], dtype=np.int32)

    # Multi-layer sculpted walnut wood track: drop shadow -> dark oak lip -> warm walnut plank -> recessed dark rail groove -> brass pin rails!
    cv2.polylines(bg_base, [poly_sh], True, (186, 178, 166), 76, cv2.LINE_AA)
    cv2.polylines(bg_base, [poly], True, (68, 96, 138), 74, cv2.LINE_AA)       # Outer dark walnut bevel (BGR)
    cv2.polylines(bg_base, [poly], True, (108, 152, 202), 62, cv2.LINE_AA)     # Rich warm walnut wood body
    cv2.polylines(bg_base, [poly], True, (132, 178, 224), 48, cv2.LINE_AA)     # Lit wood rim
    cv2.polylines(bg_base, [poly], True, (76, 108, 150), 26, cv2.LINE_AA)      # Recessed carved groove
    cv2.polylines(bg_base, [poly], True, (148, 198, 232), 6, cv2.LINE_AA)      # Center gleaming brass wire rail!

    # Decorative brass track studs around circuit
    for k in range(0, n_seg, 24):
        sx, sy = int(pts_f[k][0]), int(pts_f[k][1])
        cv2.circle(bg_base, (sx, sy), 6, (92, 168, 218), -1, cv2.LINE_AA)
        cv2.circle(bg_base, (sx, sy), 6, (62, 88, 120), 1, cv2.LINE_AA)

    # Prime count (11 marbles) is coprime to 2 & 3 -> GUARANTEED zero collisions at every figure-8/clover crossing (Swiss clockwork near-misses!)
    n_marbles = 11
    styles = ["steel", "gold", "copper"]
    events = []
    # Trigger tactile walnut-steel chime every time a marble passes the central brass gate (22 crisp rhythmic beats in 8s!)
    for k in range(n_marbles * 2):
        t_ev = (k / float(n_marbles * 2)) * duration
        events.append((t_ev, PENTATONIC[(k % 8) + 2]))

    for f_i in range(n_frames):
        u = f_i / float(n_frames)
        frame = bg_base.copy()
        for mi in range(n_marbles):
            # Evenly phased around circuit; exact 1 revolution per loop -> mathematically 100% seamless!
            t_rad = 2.0 * math.pi * ((u + mi / float(n_marbles)) % 1.0)
            mx, my = _track_point(t_rad, cx, cy, rx, ry, mode)
            _draw_metallic_marble(frame, int(mx), int(my), 25, styles[mi % len(styles)])
        proc.stdin.write(frame.tobytes())
    return events


# ---------------------------------------------------------------------------
# Main Runner
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", choices=["obsidian", "cyber", "random", "auto"], default="random")
    parser.add_argument("--pattern", choices=ALL_PATTERNS + ["auto"], default="auto")
    args, _ = parser.parse_known_args()

    ep, seed, ts, theme = next_episode("perfect_loop_asmr", args.theme)
    pattern = args.pattern if args.pattern in ALL_PATTERNS else ALL_PATTERNS[(ep - 1) % len(ALL_PATTERNS)]
    pmeta = PATTERN_META[pattern]

    duration = 8.0
    n_frames = int(round(duration * FPS))  # Exact 480 frames!

    raw_mp4 = WORK_DIR / f"f07_loop_{pattern}_{theme}_ep{ep}_raw.mp4"
    proc = open_nvenc_pipe(raw_mp4)
    print(f"[07 Perfect Loop ASMR | {pattern} | {pmeta['inst']}] Rendering exact {duration:.1f}s seamless 60 FPS loop Ep #{ep}...")
    try:
        if pattern == "orbital_rings":
            events = render_orbital_rings(proc, duration, n_frames, theme, ep, seed)
        elif pattern == "pendulum_wave":
            events = render_pendulum_wave(proc, duration, n_frames, theme, ep, seed)
        elif pattern == "polygon_vortex":
            events = render_polygon_vortex(proc, duration, n_frames, theme, ep, seed)
        elif pattern == "dna_helix":
            events = render_dna_helix(proc, duration, n_frames, theme, ep, seed)
        else:
            events = render_studio_wood_track(proc, duration, n_frames, theme, ep, seed)
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    audio = mix_seamless_audio(duration, pmeta["inst"], events)
    out_mp4 = OUTPUT_DIR / f"07_perfect_loop_{pattern}_{theme}_ep{ep:02d}_{ts}.mp4"
    write_wav_and_mux(raw_mp4, audio, duration, out_mp4, WORK_DIR)
    write_video_meta(
        out_mp4,
        pmeta["title"],
        pmeta["caption"],
        {"format": "07_perfect_loop_asmr", "pattern": pattern, "instrument": pmeta["inst"], "theme": theme},
    )
    print(f"[07 Perfect Loop ASMR | {pattern}] DONE ({duration:.1f}s seamless!) -> {out_mp4}")


if __name__ == "__main__":
    main()
