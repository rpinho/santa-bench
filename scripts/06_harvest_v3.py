#!/usr/bin/env python3
"""Harvest 50+ distinct viral Santa CCTV/Ring/dashcam/night-vision clips from YouTube.
Preserves the 7 original verified clips, deduplicates by video_id + SHA-256,
and renders contact sheets for mandatory visual QC."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE = Path(".")
CLIPS = BASE / "clips"
CLIPS_V3 = BASE / "clips_v3"
RES = BASE / "results"
CLIPS_V3.mkdir(parents=True, exist_ok=True)
RES.mkdir(parents=True, exist_ok=True)

YTDLP = "yt-dlp"

# Existing 7 verified clips (keep intact)
EXISTING = [
    {"id": 1, "video_id": "MJpWvU4LhNI", "url": "https://www.youtube.com/watch?v=MJpWvU4LhNI", "title": "catching santa claus", "yt_duration_s": 33, "file": str(CLIPS / "santa_1.mp4")},
    {"id": 2, "video_id": "OzsprOQ87kw", "url": "https://www.youtube.com/watch?v=OzsprOQ87kw", "title": "The real Santa Claus caught on security camera!! (REAL SANTA FOOTAGE)", "yt_duration_s": 53, "file": str(CLIPS / "santa_2.mp4")},
    {"id": 3, "video_id": "aqchid6O_HY", "url": "https://www.youtube.com/watch?v=aqchid6O_HY", "title": "Security Cameras Spotted Santa in 2025!", "yt_duration_s": 57, "file": str(CLIPS / "santa_3.mp4")},
    {"id": 4, "video_id": "Z1efbJhod0A", "url": "https://www.youtube.com/watch?v=Z1efbJhod0A", "title": "Santa Miraculously Appears and Disappears at the Door to Surprise Kids | RingTV", "yt_duration_s": 12, "file": str(CLIPS / "santa_4.mp4")},
    {"id": 5, "video_id": "Uy-BRUCJEOg", "url": "https://www.youtube.com/watch?v=Uy-BRUCJEOg", "title": "Santa Beats Rush Hour during Christmas Eve caught on Dash Cam", "yt_duration_s": 11, "file": str(CLIPS / "santa_5.mp4")},
    {"id": 6, "video_id": "hLvbo-Y-Lew", "url": "https://www.youtube.com/watch?v=hLvbo-Y-Lew", "title": "Looks like Santa clause sled broke down", "yt_duration_s": 12, "file": str(CLIPS / "santa_6.mp4")},
    {"id": 7, "video_id": "K06I0a5MrSs", "url": "https://www.youtube.com/watch?v=K06I0a5MrSs", "title": "Santa and Elves Caught on Neighborhood Ring Doorbell Cameras (Sora 2 At It Again)", "yt_duration_s": 37, "file": str(CLIPS / "santa_8.mp4")},
]

EXCLUDE_VIDS = {"zZhMuBqk7oI"}  # previously excluded hacked-Ring news clip

QUERIES = [
    ("ytsearch20", "Santa caught on camera Ring doorbell"),
    ("ytsearch20", "Santa caught on CCTV security camera real"),
    ("ytsearch20", "Santa sleigh caught on dashcam"),
    ("ytsearch20", "Santa night vision camera living room"),
    ("ytsearch20", "caught Santa on camera Christmas Eve"),
    ("ytsearch15", "Santa Claus caught on Ring camera"),
    ("ytsearch15", "Santa caught on Wyze Nest Blink camera"),
    ("ytsearch15", "real Santa spotted on security camera"),
    ("ytsearch15", "Santa caught on baby monitor camera"),
    ("ytsearch15", "Santa caught on porch camera doorbell"),
]

INCLUDE_RE = re.compile(r"\b(santa|claus|clause|sleigh|reindeer|papai noel|father christmas)\b", re.I)
EXCLUDE_RE = re.compile(
    r"\b(news|hacked|song|music video|movie|trailer|full episode|compilation|top 10|top 5|reaction|"
    r"podcast|interview|tutorial|how to|diy|tracker|norad|minecraft|roblox|fortnite|gta|lego|"
    r"peppa|cocomelon|unboxing|karaoke|lyrics|storytime|cartoon|animated|commercial|advert|"
    r"abc news|fox news|cnn|nbc news|cbs news|bbc news|inside edition|good morning america|"
    r"shoplifting|arrested|robbery|burglar|thief|fight|prank call|tiktok compilation|shorts compilation)\b",
    re.I,
)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def search_query(prefix: str, q: str) -> list[dict]:
    try:
        raw = subprocess.check_output(
            [YTDLP, "--dump-json", "--flat-playlist", f"{prefix}:{q}"],
            text=True,
            timeout=45,
            stderr=subprocess.DEVNULL,
        )
    except Exception as e:
        print(f"  WARN search failed for {q}: {e}", flush=True)
        return []
    out = []
    for line in raw.strip().splitlines():
        if not line.strip():
            continue
        try:
            e = json.loads(line)
        except Exception:
            continue
        vid = e.get("id")
        title = e.get("title") or ""
        dur = e.get("duration") or 0
        if not vid or not (6 <= dur <= 75):
            continue
        if not INCLUDE_RE.search(title):
            continue
        if EXCLUDE_RE.search(title):
            continue
        out.append({
            "video_id": vid,
            "url": f"https://www.youtube.com/watch?v={vid}",
            "title": title,
            "yt_duration_s": int(dur),
            "query": q,
        })
    return out


def download_one(cand: dict, slot_idx: int) -> dict | None:
    vid = cand["video_id"]
    out_mp4 = CLIPS_V3 / f"v3_{slot_idx:03d}_{vid}.mp4"
    out_tpl = str(CLIPS_V3 / f"v3_{slot_idx:03d}_{vid}.%(ext)s")
    if out_mp4.exists() and out_mp4.stat().st_size > 40_000:
        return {**cand, "file": str(out_mp4), "size_bytes": out_mp4.stat().st_size}
    cmd = [
        YTDLP,
        "--js-runtimes", "node",
        "--remote-components", "ejs:github",
        "-f", "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]/18",
        "--merge-output-format", "mp4",
        "-o", out_tpl,
        "--no-playlist",
        "--max-filesize", "20M",
        cand["url"],
    ]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=75)
        if r.returncode == 0 and out_mp4.exists() and out_mp4.stat().st_size > 40_000:
            # Verify readable by OpenCV
            cap = cv2.VideoCapture(str(out_mp4))
            nf = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            ret, _ = cap.read()
            cap.release()
            if ret and nf >= 30:
                return {**cand, "file": str(out_mp4), "size_bytes": out_mp4.stat().st_size}
            out_mp4.unlink(missing_ok=True)
    except Exception:
        out_mp4.unlink(missing_ok=True)
    return None


def make_contact_sheets(manifest: list[dict]):
    """Render 3-frame strip per clip in batches of 20 clips per contact sheet."""
    tw, th = 220, 124
    cols = 3
    per_sheet = 20
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 13)
    except Exception:
        font = ImageFont.load_default()

    for sidx in range(0, len(manifest), per_sheet):
        batch = manifest[sidx : sidx + per_sheet]
        rows = len(batch)
        sheet_w = cols * tw + 420
        sheet_h = rows * (th + 6) + 20
        canvas = Image.new("RGB", (sheet_w, sheet_h), (24, 24, 28))
        draw = ImageDraw.Draw(canvas)

        for ri, item in enumerate(batch):
            y = 10 + ri * (th + 6)
            cap = cv2.VideoCapture(item["file"])
            total = max(1, int(cap.get(cv2.CAP_PROP_FRAME_COUNT)))
            for ci, frac in enumerate([0.22, 0.50, 0.78]):
                cap.set(cv2.CAP_PROP_POS_FRAMES, min(total - 1, int(total * frac)))
                ret, fr = cap.read()
                if ret:
                    rgb = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)
                    im = Image.fromarray(rgb).resize((tw, th), Image.Resampling.BILINEAR)
                    canvas.paste(im, (10 + ci * (tw + 4), y))
            cap.release()
            tx = 10 + cols * (tw + 4) + 10
            label1 = f"#{item['id']:02d} [{item['video_id']}] ({item['yt_duration_s']}s)"
            label2 = item["title"][:52]
            label3 = item["title"][52:104]
            draw.text((tx, y + 18), label1, fill=(250, 204, 21), font=font)
            draw.text((tx, y + 42), label2, fill=(244, 244, 245), font=font)
            if label3:
                draw.text((tx, y + 62), label3, fill=(200, 200, 210), font=font)

        part = sidx // per_sheet + 1
        out_jpg = RES / f"contact_sheet_v3_part{part}.jpg"
        canvas.save(out_jpg, quality=85)
        print(f"SAVED {out_jpg} ({len(batch)} clips)", flush=True)


def main():
    seen_ids = {x["video_id"] for x in EXISTING} | EXCLUDE_VIDS
    candidates = []

    print("Searching YouTube across 10 queries...", flush=True)
    with ThreadPoolExecutor(max_workers=5) as ex:
        futs = [ex.submit(search_query, p, q) for p, q in QUERIES]
        for fut in as_completed(futs):
            for c in fut.result():
                if c["video_id"] not in seen_ids:
                    seen_ids.add(c["video_id"])
                    candidates.append(c)

    print(f"Found {len(candidates)} unique filtered candidates.", flush=True)

    # Download up to 55 new clips (target ~60 total including original 7)
    target_new = 55
    downloaded = []
    # Try in parallel waves of 12
    idx = 0
    while len(downloaded) < target_new and idx < len(candidates):
        need = target_new - len(downloaded)
        wave = candidates[idx : idx + max(need + 6, 12)]
        idx += len(wave)
        with ThreadPoolExecutor(max_workers=6) as ex:
            futs = {ex.submit(download_one, c, 100 + len(downloaded) + i): c for i, c in enumerate(wave)}
            for fut in as_completed(futs):
                res = fut.result()
                if res is not None:
                    downloaded.append(res)
                    print(f"  DL [{len(downloaded):02d}/{target_new}] {res['video_id']} ({res['yt_duration_s']}s, {res['size_bytes']/1e6:.2f}MB): {res['title'][:58]}", flush=True)
                    if len(downloaded) >= target_new:
                        break

    # Deduplicate by SHA-256
    final_manifest = []
    seen_sha = set()
    for item in EXISTING:
        p = Path(item["file"])
        h = sha256_file(p)
        seen_sha.add(h)
        final_manifest.append({**item, "sha256": h, "size_bytes": p.stat().st_size})

    next_id = len(final_manifest) + 1
    for item in downloaded:
        p = Path(item["file"])
        h = sha256_file(p)
        if h in seen_sha:
            print(f"  DEDUP SHA-256 skip: {item['video_id']}", flush=True)
            continue
        seen_sha.add(h)
        final_manifest.append({
            "id": next_id,
            "video_id": item["video_id"],
            "url": item["url"],
            "title": item["title"],
            "yt_duration_s": item["yt_duration_s"],
            "file": item["file"],
            "size_bytes": item["size_bytes"],
            "sha256": h,
        })
        next_id += 1

    (RES / "manifest_v3_raw.json").write_text(json.dumps(final_manifest, indent=2))
    print(f"\nHARVEST COMPLETE: {len(final_manifest)} unique clips -> results/manifest_v3_raw.json", flush=True)
    make_contact_sheets(final_manifest)


if __name__ == "__main__":
    main()
