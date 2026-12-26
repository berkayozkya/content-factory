"""
Physics Format #7 (PRO Viral ASMR Suite v2): Meditative Seamless Chaos-to-Order Loops!
(content-factory/channels/physics/07_perfect_loop_asmr.py)

Upgraded to User Specs (ZERO text on screen, optical vertical centering cy=910, 5x slower hypnotic pacing):
  - Exact mathematical periodicity: Frame N == Frame 0 to 1e-12 precision + wrap-around seamless audio!
  - ZERO messy connecting wires between orbs — pure luminous orbs + silky continuous tapered neon ribbons!
  - 5 Distinct Meditative Loop Patterns (auto-rotating):
      1) orbital_rings     : 11 phase-locked orbs on concentric tracks (24s, 5x slower chaos->order, Crystal Kalimba)
      2) pendulum_wave     : 13 slow luminous pendulums weaving braids & straight-line sync (24s, Wooden Marimba)
      3) polygon_vortex    : 12 slow sacred counter-rotating polygons with gliding perimeter ribbons (24s, Glass Harp)
      4) polyrhythm_arc    : 13 nested glowing semi-circle arcs bouncing off a crystal soundbar (24s, Felt Piano Harp)
      5) studio_wood_track : Warm sunlit walnut & brass infinity track with exact center-crossing glow sync (14s, Wood-Metal)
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
    "polyrhythm_arc",
    "studio_wood_track",
]

# Lush extended C-major pentatonic frequencies (Hz)
PENTATONIC = [
    261.63, 293.66, 329.63, 392.00, 440.00,
    523.25, 587.33, 659.25, 783.99, 880.00,
    1046.50, 1174.66, 1318.51, 1567.98, 1760.00, 2093.00,
]

PATTERN_META = {
    "orbital_rings": {
        "duration": 24.0,
        "title": "Wait for the Perfect Alignment — Hypnotic Orbital ASMR Loop #shorts",
        "caption": "Watch chaos slowly melt back into a perfect straight line — seamless loop!\n\n#shorts #satisfying #asmr #oddlysatisfying #loop",
        "inst": "kalimba",
    },
    "pendulum_wave": {
        "duration": 24.0,
        "title": "Slow Polyrhythm Pendulum Wave — From Chaos to Order #shorts",
        "caption": "Turn up the sound and watch the wave split into twin braids and align again!\n\n#shorts #satisfying #pendulum #asmr #oddlysatisfying",
        "inst": "marimba",
    },
    "polygon_vortex": {
        "duration": 24.0,
        "title": "12 Slow Sacred Polygons — Hypnotic Glass Harp ASMR Loop #shorts",
        "caption": "Pure slow-motion geometric harmony — seamless 60 FPS loop!\n\n#shorts #satisfying #geometry #asmr #oddlysatisfying",
        "inst": "glass_harp",
    },
    "polyrhythm_arc": {
        "duration": 24.0,
        "title": "13 Polyrhythm Arcs — Wait for the Harmonic Sync! #shorts",
        "caption": "Every bounce plays a note — wait until all 13 orbs strike in perfect unison!\n\n#shorts #satisfying #polyrhythm #asmr #oddlysatisfying",
        "inst": "felt_piano",
    },
    "studio_wood_track": {
        "duration": 14.0,
        "title": "Steel Marbles on a Walnut Infinity Track — Pure ASMR Loop #shorts",
        "caption": "Precision clockwork crossings on walnut & brass — zero collisions, endless loop!\n\n#shorts #marblerun #asmr #satisfying #oddlysatisfying",
        "inst": "wood_metal",
    },
}


# ---------------------------------------------------------------------------
# 5 Studio ASMR Acoustic Instruments (Seamless Wrap-Around Mixing!)
# ---------------------------------------------------------------------------

def synth_asmr_note(inst: str, freq: float) -> np.ndarray:
    if inst == "marimba":
        dur = 0.68
        n = int(dur * SR)
        t = np.linspace(0, dur, n, endpoint=False)
        env = (1.0 - np.exp(-t * 420.0)) * np.exp(-t * 6.4)
        knock = np.sin(2 * np.pi * (freq * 3.98) * t) * np.exp(-t * 46.0) * 0.26
        body = (0.78 * np.sin(2 * np.pi * freq * t) + 0.18 * np.sin(2 * np.pi * (freq * 2.0) * t)) * env
        return (body + knock) * 0.44

    if inst == "glass_harp":
        dur = 1.05
        n = int(dur * SR)
        t = np.linspace(0, dur, n, endpoint=False)
        env = (1.0 - np.exp(-t * 24.0)) * np.exp(-t * 3.2)
        vib = 1.0 + 0.0025 * np.sin(2 * np.pi * 4.8 * t)
        s = (
            0.70 * np.sin(2 * np.pi * freq * vib * t)
            + 0.22 * np.sin(2 * np.pi * (freq * 2.0) * t)
            + 0.08 * np.sin(2 * np.pi * (freq * 3.0) * t)
        )
        return s * env * 0.34

    if inst == "felt_piano":
        dur = 0.96
        n = int(dur * SR)
        t = np.linspace(0, dur, n, endpoint=False)
        env = (1.0 - np.exp(-t * 180.0)) * np.exp(-t * 3.8)
        ping = np.sin(2 * np.pi * min(4500.0, freq * 3.0) * t) * np.exp(-t * 95.0) * 0.14
        s = (
            0.66 * np.sin(2 * np.pi * freq * t)
            + 0.24 * np.sin(2 * np.pi * (freq * 2.0) * t) * np.exp(-t * 2.4)
            + 0.10 * np.sin(2 * np.pi * (freq * 3.0) * t) * np.exp(-t * 5.2)
        )
        return (s * env + ping) * 0.40

    if inst == "wood_metal":
        dur = 0.46
        n = int(dur * SR)
        t = np.linspace(0, dur, n, endpoint=False)
        click = np.sin(2 * np.pi * (freq * 4.5) * t) * np.exp(-t * 150.0) * 0.36
        wood = (0.76 * np.sin(2 * np.pi * freq * t) + 0.24 * np.sin(2 * np.pi * (freq * 2.75) * t) * np.exp(-t * 24.0))
        env = (1.0 - np.exp(-t * 520.0)) * np.exp(-t * 9.5)
        return (wood * env + click) * 0.46

    # Default: crystal kalimba thumb-piano
    dur = 0.78
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    env = (1.0 - np.exp(-t * 360.0)) * np.exp(-t * 5.4)
    tine = (
        0.72 * np.sin(2 * np.pi * freq * t)
        + 0.20 * np.sin(2 * np.pi * (freq * 2.92) * t) * np.exp(-t * 18.0)
        + 0.08 * np.sin(2 * np.pi * (freq * 5.4) * t) * np.exp(-t * 36.0)
    )
    return tine * env * 0.42


def mix_seamless_audio(duration: float, inst: str, events: List[Tuple[float, float]]) -> np.ndarray:
    """Wrap-around circular audio buffer so reverb tails at t=duration seamlessly loop into t=0.0!"""
    n_tot = int(round(duration * SR))
    buf = np.zeros(n_tot, dtype=np.float64)
    t_arr = np.linspace(0.0, duration, n_tot, endpoint=False)
    base_f = round(130.81 * duration) / duration
    fifth_f = round(196.00 * duration) / duration
    pad_gain = 0.042 if inst != "wood_metal" else 0.022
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


def _draw_silky_ribbon(frame: np.ndarray, pts: List[Tuple[int, int]], bgr: Tuple[int, int, int], max_w: float) -> None:
    """Draws a 2-pass continuous tapered neon comet ribbon (oldest -> newest, ZERO dotted gaps!)."""
    n = len(pts)
    if n < 2:
        return
    for i in range(1, n):
        frac = i / float(n - 1)
        glow_c = tuple(int(c * (frac ** 1.45) * 0.72) for c in bgr)
        cv2.line(frame, pts[i - 1], pts[i], glow_c, max(2, int(max_w * frac)), cv2.LINE_AA)
    for i in range(1, n):
        frac = i / float(n - 1)
        if frac > 0.35:
            core_c = tuple(int(min(255, c * 0.50 + 135) * (frac ** 1.2)) for c in bgr)
            cv2.line(frame, pts[i - 1], pts[i], core_c, max(1, int(max_w * 0.38 * frac)), cv2.LINE_AA)


# ---------------------------------------------------------------------------
# Pattern 1: Slow Orbital Rings (24s Meditative Chaos->Order, Zero Cross-Wires!)
# ---------------------------------------------------------------------------

def render_orbital_rings(proc, duration: float, n_frames: int, theme: str, ep: int, seed: int) -> List[Tuple[float, float]]:
    n_orbs = 11
    cx, cy = W // 2, 910
    r_min, r_max = 92.0, 424.0
    bg_base = build_theme_backdrop(theme, seed=seed)
    for i in range(n_orbs):
        frac = i / float(n_orbs - 1)
        ri = int(r_min + frac * (r_max - r_min))
        cv2.circle(bg_base, (cx, cy), ri, (38, 46, 64) if theme != "cyber" else (22, 54, 42), 2, cv2.LINE_AA)
    # Subtle luminous 12-o'clock alignment trigger laser (only upper radius where notes trigger!)
    cv2.line(bg_base, (cx, cy - int(r_max) - 24), (cx, cy - int(r_min) + 18), (92, 118, 160), 3, cv2.LINE_AA)

    base_cycles = 2
    orbs = []
    for i in range(n_orbs):
        frac = i / float(n_orbs - 1)
        hue = (0.52 + frac * 0.48) % 1.0 if theme != "cyber" else (0.28 + frac * 0.42) % 1.0
        rf, gf, bf = colorsys.hsv_to_rgb(hue, 0.88, 1.0)
        orbs.append({
            "r": r_min + frac * (r_max - r_min),
            "cycles": base_cycles + i,  # 2..12 laps over 24s (~5x slower! True chaos->order zen!)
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
        rib_ov = np.zeros_like(frame)

        for o in orbs:
            # Silky continuous curved comet arc trail (additive neon -> fades to pure transparent, zero black tips!)
            n_tr = 20
            step_u = 0.0022 / max(1.0, o["cycles"] / 4.5)
            tr_pts = []
            for ti in range(n_tr, -1, -1):
                u_p = (u - ti * step_u) % 1.0
                ang_p = -math.pi * 0.5 + 2.0 * math.pi * o["cycles"] * u_p
                tr_pts.append((int(cx + math.cos(ang_p) * o["r"]), int(cy + math.sin(ang_p) * o["r"])))
            _draw_silky_ribbon(rib_ov, tr_pts, o["bgr"], max_w=17.0)
        cv2.add(frame, rib_ov, frame)

        for o in orbs:
            ang = -math.pi * 0.5 + 2.0 * math.pi * o["cycles"] * u
            ox, oy = int(cx + math.cos(ang) * o["r"]), int(cy + math.sin(ang) * o["r"])
            phase = (o["cycles"] * u) % 1.0
            dist_apex = min(phase, 1.0 - phase)
            glow = max(0.0, 1.0 - dist_apex * 14.0)
            rad = int(15 + glow * 6)
            if glow > 0.06:
                rip_r = int(rad + 8 + (1.0 - glow) * 28)
                cv2.circle(frame, (ox, oy), rip_r, tuple(int(c * glow * 0.85) for c in o["bgr"]), 2, cv2.LINE_AA)
                cv2.circle(frame, (ox, oy), rad + 11, tuple(int(c * glow * 0.55) for c in o["bgr"]), -1, cv2.LINE_AA)
            cv2.circle(frame, (ox, oy), rad, o["bgr"], -1, cv2.LINE_AA)
            cv2.circle(frame, (ox, oy), rad, (255, 255, 255), 3, cv2.LINE_AA)
            cv2.circle(frame, (ox - 4, oy - 4), max(2, rad // 4), (255, 255, 255), -1, cv2.LINE_AA)

        frame = apply_fast_bloom(frame, strength=0.46)
        proc.stdin.write(frame.tobytes())
    return events


# ---------------------------------------------------------------------------
# Pattern 2: Slow Polyrhythmic Pendulum Wave (24s, 5x Slower, Zero Cross-Wires!)
# ---------------------------------------------------------------------------

def render_pendulum_wave(proc, duration: float, n_frames: int, theme: str, ep: int, seed: int) -> List[Tuple[float, float]]:
    n_bobs = 13
    cx = W // 2
    y_top, y_bot = 390, 1430  # Optical center cy = 910!
    amp_x = 385.0
    bg_base = build_theme_backdrop(theme, seed=seed + 17)

    cv2.line(bg_base, (cx, y_top - 45), (cx, y_bot + 45), (72, 98, 138), 3, cv2.LINE_AA)
    ys = [int(y_top + (i / float(n_bobs - 1)) * (y_bot - y_top)) for i in range(n_bobs)]
    for y in ys:
        cv2.line(bg_base, (int(cx - amp_x), y), (int(cx + amp_x), y), (30, 38, 56), 2, cv2.LINE_AA)
        cv2.circle(bg_base, (int(cx - amp_x), y), 4, (58, 72, 98), -1, cv2.LINE_AA)
        cv2.circle(bg_base, (int(cx + amp_x), y), 4, (58, 72, 98), -1, cv2.LINE_AA)

    bobs = []
    for i in range(n_bobs):
        frac = i / float(n_bobs - 1)
        hue = (0.04 + frac * 0.56) % 1.0  # Warm gold -> emerald -> cyan -> sapphire
        rf, gf, bf = colorsys.hsv_to_rgb(hue, 0.86, 1.0)
        bobs.append({
            "y": ys[i],
            "cycles": 2 + i,  # 2..14 full swings in 24s (~5.1x slower! Silky twin-braid & triple-wave zen!)
            "bgr": (int(bf * 255), int(gf * 255), int(rf * 255)),
            "freq": PENTATONIC[i % len(PENTATONIC)],
        })

    # Crisp wooden marimba note every time a bob glides through the glowing center alignment line!
    events = []
    for b in bobs:
        for k in range(b["cycles"] * 2):
            events.append(((k / float(b["cycles"] * 2)) * duration, b["freq"]))

    for f_i in range(n_frames):
        u = f_i / float(n_frames)
        frame = bg_base.copy()
        rib_ov = np.zeros_like(frame)

        for b in bobs:
            # Silky continuous horizontal comet ribbon (additive neon -> zero dark tail cutover!)
            n_tr = 18
            step_u = 0.0020 / max(1.0, b["cycles"] / 4.5)
            tr_pts = []
            for ti in range(n_tr, -1, -1):
                up = (u - ti * step_u) % 1.0
                xp = int(cx + math.sin(2.0 * math.pi * b["cycles"] * up) * amp_x)
                tr_pts.append((xp, b["y"]))
            _draw_silky_ribbon(rib_ov, tr_pts, b["bgr"], max_w=19.0)
        cv2.add(frame, rib_ov, frame)

        for b in bobs:
            ox, oy = int(cx + math.sin(2.0 * math.pi * b["cycles"] * u) * amp_x), b["y"]
            center_closeness = max(0.0, 1.0 - abs(ox - cx) / 56.0)
            rad = int(18 + center_closeness * 6)
            if center_closeness > 0.08:
                rip_r = int(rad + 8 + (1.0 - center_closeness) * 28)
                cv2.circle(frame, (ox, oy), rip_r, tuple(int(c * center_closeness * 0.85) for c in b["bgr"]), 2, cv2.LINE_AA)
                cv2.circle(frame, (ox, oy), rad + 12, tuple(int(c * center_closeness * 0.55) for c in b["bgr"]), -1, cv2.LINE_AA)
            cv2.circle(frame, (ox, oy), rad, b["bgr"], -1, cv2.LINE_AA)
            cv2.circle(frame, (ox, oy), rad, (255, 255, 255), 3, cv2.LINE_AA)
            cv2.circle(frame, (ox - 5, oy - 5), 5, (255, 255, 255), -1, cv2.LINE_AA)

        frame = apply_fast_bloom(frame, strength=0.45)
        proc.stdin.write(frame.tobytes())
    return events


# ---------------------------------------------------------------------------
# Pattern 3: Slow Sacred Polygon Vortex (24s, 5x+ Slower, Silky Ribbons!)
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
    n_rings = 12
    sides = 6 if (ep % 2 == 0) else 4  # Alternate Sacred Hexagons & Diamonds!
    cx, cy = W // 2, 910
    r_min, r_max = 88.0, 426.0
    bg_base = build_theme_backdrop("obsidian", seed=seed + 31)

    rings = []
    for i in range(n_rings):
        frac = i / float(n_rings - 1)
        hue = (0.54 + frac * 0.38) % 1.0  # Electric cyan -> sapphire -> neon violet -> magenta
        rf, gf, bf = colorsys.hsv_to_rgb(hue, 0.86, 1.0)
        # Ultra-slow meditative rotation (1 turn per 24s!) + ordered chaos->order bead harmonics!
        rot_cycles = 1 if (i % 2 == 0) else -1
        bead_cycles = 1 + (i // 2)  # 1..6 laps in 24s -> ~5x slower & snaps cleanly into sacred symmetry!
        rings.append({
            "r": r_min + frac * (r_max - r_min),
            "rot_c": rot_cycles,
            "bead_c": bead_cycles,
            "bgr": (int(bf * 255), int(gf * 255), int(rf * 255)),
            "freq": PENTATONIC[i % len(PENTATONIC)],
        })

    # Meditative glass harp chords synced to geometric alignment beats across the 24s cycle!
    events = []
    for beat in range(24):
        t_b = (beat / 24.0) * duration
        events.append((t_b, PENTATONIC[(beat * 2) % 12]))
        if beat % 6 == 0:
            events.append((t_b + 0.06, PENTATONIC[(beat * 2 + 4) % 14]))
            events.append((t_b + 0.12, PENTATONIC[(beat * 2 + 7) % 14]))

    for f_i in range(n_frames):
        u = f_i / float(n_frames)
        frame = bg_base.copy()
        rib_ov = np.zeros_like(frame)
        beads_to_draw = []
        for rg in rings:
            rot = -math.pi * 0.5 + 2.0 * math.pi * rg["rot_c"] * u
            poly = _poly_vertices(cx, cy, rg["r"], sides, rot)
            dim_bgr = tuple(int(c * 0.48) for c in rg["bgr"])
            cv2.polylines(frame, [poly], True, dim_bgr, 3, cv2.LINE_AA)
            for vx, vy in poly:
                cv2.circle(frame, (int(vx), int(vy)), 4, rg["bgr"], -1, cv2.LINE_AA)

            for b_off in (0.0, 0.5):
                n_tr = 14
                step_u = 0.0024 / max(1.0, rg["bead_c"] / 3.0)
                tr_pts = []
                for ti in range(n_tr, -1, -1):
                    up = (u - ti * step_u) % 1.0
                    rot_p = -math.pi * 0.5 + 2.0 * math.pi * rg["rot_c"] * up
                    tr_pts.append(_point_on_poly(cx, cy, rg["r"], sides, rot_p, rg["bead_c"] * up + b_off))
                _draw_silky_ribbon(rib_ov, tr_pts, rg["bgr"], max_w=13.0)
                beads_to_draw.append((tr_pts[-1][0], tr_pts[-1][1], rg["bgr"]))
        cv2.add(frame, rib_ov, frame)
        for bx, by, col_b in beads_to_draw:
            cv2.circle(frame, (bx, by), 11, col_b, -1, cv2.LINE_AA)
            cv2.circle(frame, (bx, by), 11, (255, 255, 255), 2, cv2.LINE_AA)

        frame = apply_fast_bloom(frame, strength=0.48)
        proc.stdin.write(frame.tobytes())
    return events


# ---------------------------------------------------------------------------
# Pattern 4 (NEW!): Polyrhythmic Semi-Circle Arc Bounce (24s Chaos->Order ASMR!)
# ---------------------------------------------------------------------------

def render_polyrhythm_arc(proc, duration: float, n_frames: int, theme: str, ep: int, seed: int) -> List[Tuple[float, float]]:
    """
    Viral classic: 13 glowing orbs gliding along 13 nested semi-circular neon arcs,
    bouncing off a gleaming horizontal crystal soundbar at left & right endpoints!
    Starts & ends in massive 13-orb unison chord, weaving hypnotic slow waves in between.
    """
    n_arcs = 13
    cx = W // 2
    base_y = 1130  # Optical center of semi-circle dome spans y=690..1130 -> centered right around y=910!
    r_min, r_max = 76.0, 444.0
    bg_base = build_theme_backdrop(theme, seed=seed + 41)

    # Subtle glowing nested semi-circle tracks (upper half: 180 deg -> 360 deg in OpenCV coords)
    for i in range(n_arcs):
        frac = i / float(n_arcs - 1)
        ri = int(r_min + frac * (r_max - r_min))
        tr_col = (40, 50, 72) if theme != "cyber" else (22, 58, 44)
        cv2.ellipse(bg_base, (cx, base_y), (ri, ri), 0, 180, 360, tr_col, 2, cv2.LINE_AA)

    # Gleaming horizontal crystal impact soundbar across left & right arc endpoints!
    bar_x1, bar_x2 = int(cx - r_max - 26), int(cx + r_max + 26)
    cv2.line(bg_base, (bar_x1, base_y), (bar_x2, base_y), (110, 138, 178), 5, cv2.LINE_AA)
    cv2.line(bg_base, (bar_x1, base_y), (bar_x2, base_y), (220, 238, 255), 2, cv2.LINE_AA)

    arcs = []
    for i in range(n_arcs):
        frac = i / float(n_arcs - 1)
        hue = (0.56 - frac * 0.48) % 1.0 if theme != "cyber" else (0.30 + frac * 0.44) % 1.0
        rf, gf, bf = colorsys.hsv_to_rgb(hue, 0.88, 1.0)
        arcs.append({
            "r": r_min + frac * (r_max - r_min),
            "cycles": 2 + i,  # 2..14 round-trips in 24s (4..28 endpoint bounces -> graceful slow wave!)
            "bgr": (int(bf * 255), int(gf * 255), int(rf * 255)),
            "freq": PENTATONIC[i % len(PENTATONIC)],
        })

    # Exact musical ping at every left (phase=0.5) & right (phase=0.0) soundbar strike!
    events = []
    for a in arcs:
        for k in range(a["cycles"] * 2):
            events.append(((k / float(a["cycles"] * 2)) * duration, a["freq"]))

    def _arc_xy(r: float, cycles: int, u_val: float) -> Tuple[int, int]:
        # theta in [0, pi]: 0 = right endpoint (+r, 0), pi = left endpoint (-r, 0), pi/2 = top apex!
        theta = 0.5 * math.pi * (1.0 - math.cos(2.0 * math.pi * cycles * u_val))
        return int(cx + math.cos(theta) * r), int(base_y - math.sin(theta) * r)

    for f_i in range(n_frames):
        u = f_i / float(n_frames)
        frame = bg_base.copy()
        rib_ov = np.zeros_like(frame)

        for a in arcs:
            n_tr = 18
            step_u = 0.0020 / max(1.0, a["cycles"] / 4.5)
            tr_pts = [_arc_xy(a["r"], a["cycles"], (u - ti * step_u) % 1.0) for ti in range(n_tr, -1, -1)]
            _draw_silky_ribbon(rib_ov, tr_pts, a["bgr"], max_w=16.0)
        cv2.add(frame, rib_ov, frame)

        for a in arcs:
            ox, oy = _arc_xy(a["r"], a["cycles"], u)
            ph = (a["cycles"] * u) % 0.5
            dist_hit = min(ph, 0.5 - ph)
            glow = max(0.0, 1.0 - dist_hit * 18.0)
            rad = int(14 + glow * 6)
            if glow > 0.06:
                rip_r = int(rad + 6 + (1.0 - glow) * 34)
                cv2.circle(frame, (ox, base_y), rip_r, tuple(int(c * glow * 0.90) for c in a["bgr"]), 2, cv2.LINE_AA)
                cv2.circle(frame, (ox, base_y), rad + 10, tuple(int(c * glow * 0.55) for c in a["bgr"]), -1, cv2.LINE_AA)
            cv2.circle(frame, (ox, oy), rad, a["bgr"], -1, cv2.LINE_AA)
            cv2.circle(frame, (ox, oy), rad, (255, 255, 255), 3, cv2.LINE_AA)
            cv2.circle(frame, (ox - 4, oy - 4), max(2, rad // 4), (255, 255, 255), -1, cv2.LINE_AA)

        frame = apply_fast_bloom(frame, strength=0.46)
        proc.stdin.write(frame.tobytes())
    return events


# ---------------------------------------------------------------------------
# Pattern 5: Warm Studio Wood & Brass Infinity Track (Exact Crossroads Glow Sync!)
# ---------------------------------------------------------------------------

def _track_point(t_rad: float, cx: float, cy: float, rx: float, ry: float, mode: int) -> Tuple[float, float]:
    """Smooth Lissajous / figure-8 infinity circuit (2*pi periodic -> 100% seamless!)."""
    if mode == 0:
        x = cx + math.sin(2.0 * t_rad) * rx
        y = cy + math.sin(t_rad) * ry
    else:
        x = cx + math.sin(3.0 * t_rad) * rx
        y = cy + math.sin(2.0 * t_rad) * ry
    return x, y


def _draw_metallic_marble(frame: np.ndarray, ox: int, oy: int, r: int, style: str) -> None:
    """Renders a realistic 3D studio-lit steel / brass / rose-gold marble with soft floor shadow."""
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
    """Warm sunlit walnut & brass infinity track with exact center-crossroads golden pulse & audio sync!"""
    cx, cy = W // 2, 910
    rx, ry = 355.0, 470.0
    mode = ep % 2

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dist_n = np.hypot((xx - cx) / 760.0, (yy - cy) / 1020.0)
    vig = np.clip(1.0 - 0.16 * (dist_n ** 2), 0.78, 1.0)
    rng = np.random.default_rng(seed + 71)
    grain = rng.normal(0.0, 1.6, (H, W, 1)).astype(np.float32)
    base_f = np.empty((H, W, 3), dtype=np.float32)
    base_f[:, :, 0] = 231.0 * vig
    base_f[:, :, 1] = 241.0 * vig
    base_f[:, :, 2] = 247.0 * vig
    bg_base = np.clip(base_f + grain, 0, 255).astype(np.uint8)

    n_seg = 480
    pts_f = [_track_point((2.0 * math.pi * k) / n_seg, cx, cy, rx, ry, mode) for k in range(n_seg)]
    poly = np.array([[int(px), int(py)] for px, py in pts_f], dtype=np.int32)
    poly_sh = np.array([[int(px) + 12, int(py) + 16] for px, py in pts_f], dtype=np.int32)

    cv2.polylines(bg_base, [poly_sh], True, (186, 178, 166), 76, cv2.LINE_AA)
    cv2.polylines(bg_base, [poly], True, (68, 96, 138), 74, cv2.LINE_AA)
    cv2.polylines(bg_base, [poly], True, (108, 152, 202), 62, cv2.LINE_AA)
    cv2.polylines(bg_base, [poly], True, (132, 178, 224), 48, cv2.LINE_AA)
    cv2.polylines(bg_base, [poly], True, (76, 108, 150), 26, cv2.LINE_AA)
    cv2.polylines(bg_base, [poly], True, (148, 198, 232), 6, cv2.LINE_AA)

    for k in range(0, n_seg, 24):
        sx, sy = int(pts_f[k][0]), int(pts_f[k][1])
        cv2.circle(bg_base, (sx, sy), 6, (92, 168, 218), -1, cv2.LINE_AA)
        cv2.circle(bg_base, (sx, sy), 6, (62, 88, 120), 1, cv2.LINE_AA)

    # Subtle inlaid brass ring marking the exact central crossroads!
    cv2.circle(bg_base, (cx, cy), 44, (105, 172, 224), 3, cv2.LINE_AA)

    # Prime 11 marbles (coprime to 2 & 3 -> exact Swiss clockwork near-misses at (cx, cy)!)
    n_marbles = 11
    styles = ["steel", "gold", "copper"]
    # Exact mathematical crossing fractions in [0, 1) where _track_point hits (cx, cy) (t_rad = 0 and pi!)
    cross_u_times = sorted((((0.0 if c_i == 0 else 0.5) - mi / float(n_marbles)) % 1.0) for mi in range(n_marbles) for c_i in (0, 1))
    events = [(u_c * duration, PENTATONIC[(idx % 8) + 2]) for idx, u_c in enumerate(cross_u_times)]

    for f_i in range(n_frames):
        u = f_i / float(n_frames)
        frame = bg_base.copy()

        # Exact golden brass crossroads halo pulse locked to the millisecond a marble zips through (cx, cy)!
        min_du = min(min(abs(u - uc), 1.0 - abs(u - uc)) for uc in cross_u_times)
        dt_cross = min_du * duration
        if dt_cross < 0.24:
            prog = dt_cross / 0.24
            al = (1.0 - prog) ** 1.4
            rip_r = int(42 + prog * 46)
            ov = frame.copy()
            cv2.circle(ov, (cx, cy), rip_r, (96, 212, 255), max(2, int(6 * al)), cv2.LINE_AA)
            cv2.circle(ov, (cx, cy), 44, (140, 226, 255), -1, cv2.LINE_AA)
            cv2.addWeighted(ov, al * 0.42, frame, 1.0 - al * 0.42, 0, frame)

        for mi in range(n_marbles):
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

    duration = float(pmeta["duration"])
    n_frames = int(round(duration * FPS))

    raw_mp4 = WORK_DIR / f"f07_loop_{pattern}_{theme}_ep{ep}_raw.mp4"
    proc = open_nvenc_pipe(raw_mp4)
    print(f"[07 Perfect Loop ASMR v2 | {pattern} | {pmeta['inst']}] Rendering exact {duration:.1f}s meditative 60 FPS loop Ep #{ep}...")
    try:
        if pattern == "orbital_rings":
            events = render_orbital_rings(proc, duration, n_frames, theme, ep, seed)
        elif pattern == "pendulum_wave":
            events = render_pendulum_wave(proc, duration, n_frames, theme, ep, seed)
        elif pattern == "polygon_vortex":
            events = render_polygon_vortex(proc, duration, n_frames, theme, ep, seed)
        elif pattern == "polyrhythm_arc":
            events = render_polyrhythm_arc(proc, duration, n_frames, theme, ep, seed)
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
    print(f"[07 Perfect Loop ASMR v2 | {pattern}] DONE ({duration:.1f}s seamless!) -> {out_mp4}")


if __name__ == "__main__":
    main()
