#!/usr/bin/env python3
"""Render narrated 16:9 (1920x1080) and 9:16 (1080x1920) Forensic Videos v3 (N=57 clips).
Synced to santa_vo_v3.wav (21.79s, Achird deadpan serious fact-checker voiceover).
Zero static charts, zero em dashes anywhere, 1.0x natural narration."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE = Path(".")
CLIPS = BASE / "clips"
RES = BASE / "results"
VO_WAV = RES / "santa_vo_v3.wav"

FPS = 30
TOTAL_S = 22.2
TOTAL_FRAMES = int(round(FPS * TOTAL_S))

FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FONT_REG = "/System/Library/Fonts/Supplemental/Arial.ttf"
FONT_MONO = "/System/Library/Fonts/Menlo.ttc"


def get_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def load_clip_frames(clip_path: Path, start_frame: int, n_frames: int) -> list[np.ndarray]:
    cap = cv2.VideoCapture(str(clip_path))
    cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)
    frames = []
    for _ in range(n_frames):
        ret, fr = cap.read()
        if not ret:
            if frames:
                frames.append(frames[-1].copy())
            else:
                break
        else:
            frames.append(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
    cap.release()
    return frames


def cover_resize(img: np.ndarray, tw: int, th: int) -> Image.Image:
    h, w = img.shape[:2]
    scale = max(tw / w, th / h)
    nw, nh = int(round(w * scale)), int(round(h * scale))
    resized = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LINEAR)
    x0 = (nw - tw) // 2
    y0 = (nh - th) // 2
    cropped = resized[y0 : y0 + th, x0 : x0 + tw]
    return Image.fromarray(cropped)


def draw_pill(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, font, bg, fg=(255, 255, 255), pad_x=18, pad_y=10):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x, y = xy
    draw.rounded_rectangle([x, y, x + tw + 2 * pad_x, y + th + 2 * pad_y], radius=10, fill=bg)
    draw.text((x + pad_x, y + pad_y - 2), text, font=font, fill=fg)
    return x + tw + 2 * pad_x, y + th + 2 * pad_y


def draw_subtitle(draw: ImageDraw.ImageDraw, w: int, h: int, text: str, vertical: bool):
    fsize = 44 if vertical else 40
    font = get_font(FONT_BOLD, fsize)
    max_chars = 28 if vertical else 52
    words = text.split()
    lines, cur = [], []
    for wd in words:
        if sum(len(x) for x in cur) + len(cur) + len(wd) <= max_chars:
            cur.append(wd)
        else:
            lines.append(" ".join(cur))
            cur = [wd]
    if cur:
        lines.append(" ".join(cur))

    y_base = int(h * (0.76 if vertical else 0.84))
    line_h = int(fsize * 1.32)
    total_h = line_h * len(lines)
    pad = 16
    max_w = max(draw.textbbox((0, 0), ln, font=font)[2] for ln in lines)
    x0 = (w - max_w) // 2 - pad * 2
    y0 = y_base - pad
    draw.rounded_rectangle([x0, y0, (w + max_w) // 2 + pad * 2, y0 + total_h + pad * 1.6], radius=14, fill=(14, 14, 18, 215))
    for i, ln in enumerate(lines):
        lw = draw.textbbox((0, 0), ln, font=font)[2]
        draw.text(((w - lw) // 2, y_base + i * line_h), ln, font=font, fill=(250, 248, 244, 255))


SUBTITLES = [
    (0.0, 3.0, "I audited 57 Santa security camera clips."),
    (3.0, 7.6, "44 fail a near-monochrome test, and 14 have verified hard cuts."),
    (7.6, 12.8, "One clock stays frozen at 11:52:17 PM for 17 seconds."),
    (12.8, 17.6, "Visiting 800 million homes in one night takes Mach 16,719."),
    (17.6, 22.2, "Twelve AI models voted blind: zero percent real."),
]


def get_sub(t: float) -> str:
    for s, e, txt in SUBTITLES:
        if s <= t < e:
            return txt
    return SUBTITLES[-1][2]


def render_variant(out_mp4: Path, width: int, height: int, vertical: bool, c4_frames, c24_frames, c3_frames, c5_frames, c7_frames):
    cmd = [
        "ffmpeg",
        "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", f"{width}x{height}",
        "-pix_fmt", "rgb24",
        "-r", str(FPS),
        "-i", "-",
        "-i", str(VO_WAV),
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    f_hud = get_font(FONT_MONO, 28 if vertical else 26)
    f_big = get_font(FONT_BOLD, 74 if vertical else 68)
    f_med = get_font(FONT_BOLD, 38 if vertical else 36)
    f_small = get_font(FONT_MONO, 24 if vertical else 22)

    for fi in range(TOTAL_FRAMES):
        t = fi / FPS

        if t < 7.6:
            # Scene 1: 0-3.8s Clip 4 RingTV full-color, 3.8-7.6s Clip 24 real IR Ring costumed adult
            if t < 3.8:
                idx = int(t * 24) % len(c4_frames)
                im = cover_resize(c4_frames[idx], width, height).convert("RGBA")
                sub_pill = "FAIL NEAR-MONOCHROME: 44 / 57 (77.2%)"
            else:
                idx = int((t - 3.8) * 24) % len(c24_frames)
                im = cover_resize(c24_frames[idx], width, height).convert("RGBA")
                sub_pill = "VERIFIED HARD CUTS: 14 / 57 (24.6%)"
            overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            d = ImageDraw.Draw(overlay)
            draw_pill(d, (44, 56 if vertical else 36), "AUDIT 01 | 57 SANTA CLIPS", f_hud, (18, 22, 30, 225))
            draw_pill(d, (44, 120 if vertical else 96), sub_pill, f_hud, (185, 28, 28, 235))
            draw_pill(d, (44, 184 if vertical else 156), "NEAR-MONOCHROME IR: 13 / 57 (22.8%)", f_small, (30, 58, 95, 225))

        elif t < 12.8:
            # Scene 2: Clip 3 crossing splice cut f=959 into frozen clock CAM 03
            local_t = t - 7.6
            idx = min(len(c3_frames) - 1, int(local_t * 30))
            raw_fr = c3_frames[idx]
            im = cover_resize(raw_fr, width, height).convert("RGBA")
            overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            d = ImageDraw.Draw(overlay)

            if idx < 40:
                draw_pill(d, (44, 56 if vertical else 36), "AUDIT 02 | CLIP 3 SKY CGI", f_hud, (18, 22, 30, 225))
                draw_pill(d, (44, 120 if vertical else 96), "SPLICE CUT INCOMING...", f_hud, (185, 28, 28, 230))
            else:
                if idx < 48:
                    d.rectangle([0, 0, width - 1, height - 1], outline=(239, 68, 68, 255), width=16)
                elapsed_frozen = (idx - 40) / 30.0
                draw_pill(d, (44, 56 if vertical else 36), "HARD SPLICE CUT: 176.3x SPIKE", f_hud, (185, 28, 28, 240))
                draw_pill(
                    d,
                    (44, 120 if vertical else 96),
                    f"OSD CLOCK FROZEN: 11:52:17 PM (+{elapsed_frozen:.1f}s)",
                    f_hud,
                    (18, 22, 30, 235),
                )
                rh, rw = raw_fr.shape[:2]
                clk_crop = Image.fromarray(raw_fr[0:48, int(rw * 0.58) : rw])
                cw = 480 if vertical else 520
                ch = int(cw * clk_crop.height / clk_crop.width)
                clk_zoom = clk_crop.resize((cw, ch), Image.Resampling.NEAREST)
                cx = width - cw - 44 if not vertical else 44
                cy = 36 if not vertical else 192
                im.paste(clk_zoom, (cx, cy))
                d.rectangle([cx - 3, cy - 3, cx + cw + 3, cy + ch + 3], outline=(239, 68, 68, 255), width=5)

        elif t < 17.6:
            # Scene 3: Clip 5 CGI Sleigh + Hypersonic Telemetry HUD
            local_t = t - 12.8
            idx = min(len(c5_frames) - 1, int(local_t * 24))
            im = cover_resize(c5_frames[idx], width, height).convert("RGBA")
            overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            d = ImageDraw.Draw(overlay)
            d.rectangle([0, 0, width, height], fill=(120, 20, 10, 48))
            draw_pill(d, (44, 56 if vertical else 36), "AUDIT 03 | AEROSPACE PHYSICS", f_hud, (18, 22, 30, 225))
            draw_pill(d, (44, 120 if vertical else 96), "800M HOMES IN 31 HOURS = 7,169 / SEC", f_hud, (30, 58, 95, 230))
            draw_pill(d, (44, 184 if vertical else 156), "SPEED: 5,735 KM/S | MACH 16,719 (1.91% c)", f_hud, (185, 28, 28, 240))
            draw_pill(d, (44, 248 if vertical else 216), "DRAG HEATING: 1.16e21 W -> INSTANT PLASMA", f_small, (18, 22, 30, 225))

        else:
            # Scene 4: Final Verdict over Clip 7 Sora 2 AI Ring Santa
            local_t = t - 17.6
            idx = min(len(c7_frames) - 1, int(local_t * 30))
            im = cover_resize(c7_frames[idx], width, height).convert("RGBA")
            overlay = Image.new("RGBA", (width, height), (12, 14, 20, 168))
            d = ImageDraw.Draw(overlay)

            cy = int(height * 0.34)
            t1 = "12 / 12 FRONTIER MODELS (BLIND, N=57)"
            t2 = "NOT REAL"
            t3 = "MEAN PROBABILITY: 0.0017%"
            t4 = "MERRY CHRISTMAS EVE"

            for text, font, y_off, color in [
                (t1, f_med, 0, (226, 232, 240, 255)),
                (t2, f_big, 70, (248, 113, 113, 255)),
                (t3, f_hud, 175, (250, 248, 244, 255)),
                (t4, f_small, 235, (148, 163, 184, 255)),
            ]:
                tw = d.textbbox((0, 0), text, font=font)[2]
                d.text(((width - tw) // 2, cy + y_off), text, font=font, fill=color)

        draw_subtitle(d, width, height, get_sub(t), vertical)
        out_img = Image.alpha_composite(im, overlay).convert("RGB")
        proc.stdin.write(out_img.tobytes())

    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"ffmpeg failed for {out_mp4} (code {ret})")
    print(f"RENDERED {out_mp4} ({out_mp4.stat().st_size / 1e6:.2f} MB)")


def main():
    data = json.loads((RES / "santa_forensics_v3.json").read_text())
    c24_file = Path(next(c["file"] for c in data["clips"] if c["video_id"] == "kNB6uyrLvfw"))

    print("Loading source clip segments...", flush=True)
    c4_frames = load_clip_frames(CLIPS / "santa_4.mp4", 20, 110)
    c24_frames = load_clip_frames(c24_file, 150, 110)
    c3_frames = load_clip_frames(CLIPS / "santa_3.mp4", 919, 180)
    c5_frames = load_clip_frames(CLIPS / "santa_5.mp4", 60, 140)
    c7_frames = load_clip_frames(CLIPS / "santa_8.mp4", 150, 160)

    render_variant(RES / "santa_forensics_v3_16x9.mp4", 1920, 1080, False, c4_frames, c24_frames, c3_frames, c5_frames, c7_frames)
    render_variant(RES / "santa_forensics_v3_9x16.mp4", 1080, 1920, True, c4_frames, c24_frames, c3_frames, c5_frames, c7_frames)

    qc_dir = RES / "video_qc_v3"
    qc_dir.mkdir(exist_ok=True)
    for tag, mp4 in [("16x9", RES / "santa_forensics_v3_16x9.mp4"), ("9x16", RES / "santa_forensics_v3_9x16.mp4")]:
        for ts in [2, 5, 10, 15, 20]:
            subprocess.run(
                [
                    "ffmpeg", "-y", "-ss", str(ts), "-i", str(mp4),
                    "-frames:v", "1", "-q:v", "2",
                    str(qc_dir / f"{tag}_t{ts:02d}s.jpg"),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
    print("EXTRACTED QC KEYFRAMES TO results/video_qc_v3/", flush=True)


if __name__ == "__main__":
    main()
