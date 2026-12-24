#!/usr/bin/env python3
"""Wave 2 harvester: add 30+ more tightly targeted Santa CCTV/Ring/Arlo/living-room clips."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import cv2
from PIL import Image, ImageDraw, ImageFont

BASE = Path(".")
CLIPS_V3 = BASE / "clips_v3"
RES = BASE / "results"
YTDLP = "yt-dlp"

QUERIES_W2 = [
    ("ytsearch25", "Santa caught on Arlo camera"),
    ("ytsearch25", "Santa caught on Nest camera"),
    ("ytsearch25", "Santa caught on Blink camera"),
    ("ytsearch25", "Santa caught on Wyze camera"),
    ("ytsearch25", "Santa caught on living room camera Christmas"),
    ("ytsearch25", "Santa caught on hidden camera delivering presents"),
    ("ytsearch25", "caught Santa on security camera Christmas morning"),
    ("ytsearch25", "Santa Claus caught on CCTV fireplace"),
    ("ytsearch25", "Santa caught on Ring doorbell 2024"),
    ("ytsearch25", "Santa caught on Ring doorbell 2025"),
    ("ytsearch25", "Santa caught on camera 2023 real"),
    ("ytsearch25", "Santa sleigh caught on camera sky"),
]

INCLUDE_RE = re.compile(r"\b(santa|claus|clause|sleigh|reindeer|father christmas)\b", re.I)
EXCLUDE_RE = re.compile(
    r"\b(news|hacked|song|music video|movie|trailer|full episode|compilation|top 10|top 5|reaction|"
    r"podcast|interview|tutorial|how to|diy|tracker|norad|minecraft|roblox|fortnite|gta|lego|arma|"
    r"peppa|cocomelon|unboxing|karaoke|lyrics|storytime|cartoon|animated|commercial|advert|"
    r"motorcycle|police|cop|arrested|criminal|shoplifting|robbery|burglar|thief|fight|upper cut|"
    r"try free|make your own|how it works|official channel|track santa|live stream|app promo|"
    r"abc news|fox news|cnn|nbc news|cbs news|bbc news|inside edition)\b",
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
    except Exception:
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
        if not vid or not (6 <= dur <= 80):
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
    out_mp4 = CLIPS_V3 / f"v3w2_{slot_idx:03d}_{vid}.mp4"
    out_tpl = str(CLIPS_V3 / f"v3w2_{slot_idx:03d}_{vid}.%(ext)s")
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


def make_sheet(batch: list[dict], out_jpg: Path):
    tw, th = 220, 124
    cols = 3
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 13)
    except Exception:
        font = ImageFont.load_default()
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
        draw.text((tx, y + 18), f"#{item['id']:02d} [{item['video_id']}] ({item['yt_duration_s']}s)", fill=(250, 204, 21), font=font)
        draw.text((tx, y + 42), item["title"][:52], fill=(244, 244, 245), font=font)
        if len(item["title"]) > 52:
            draw.text((tx, y + 62), item["title"][52:104], fill=(200, 200, 210), font=font)
    canvas.save(out_jpg, quality=85)
    print(f"SAVED {out_jpg} ({len(batch)} clips)", flush=True)


def main():
    existing = json.loads((RES / "manifest_v3_raw.json").read_text())
    seen_ids = {x["video_id"] for x in existing} | {"zZhMuBqk7oI"}
    seen_sha = {x["sha256"] for x in existing}

    candidates = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(search_query, p, q) for p, q in QUERIES_W2]
        for fut in as_completed(futs):
            for c in fut.result():
                if c["video_id"] not in seen_ids:
                    seen_ids.add(c["video_id"])
                    candidates.append(c)

    print(f"Wave 2 found {len(candidates)} new unique candidates.", flush=True)
    target_new = 35
    downloaded = []
    idx = 0
    while len(downloaded) < target_new and idx < len(candidates):
        wave = candidates[idx : idx + max(target_new - len(downloaded) + 5, 12)]
        idx += len(wave)
        with ThreadPoolExecutor(max_workers=6) as ex:
            futs = [ex.submit(download_one, c, 200 + len(downloaded) + i) for i, c in enumerate(wave)]
            for fut in as_completed(futs):
                res = fut.result()
                if res is not None:
                    h = sha256_file(Path(res["file"]))
                    if h in seen_sha:
                        continue
                    seen_sha.add(h)
                    res["sha256"] = h
                    downloaded.append(res)
                    print(f"  W2 [{len(downloaded):02d}/{target_new}] {res['video_id']} ({res['yt_duration_s']}s): {res['title'][:58]}", flush=True)
                    if len(downloaded) >= target_new:
                        break

    next_id = max(x["id"] for x in existing) + 1
    new_items = []
    for d in downloaded:
        item = {
            "id": next_id,
            "video_id": d["video_id"],
            "url": d["url"],
            "title": d["title"],
            "yt_duration_s": d["yt_duration_s"],
            "file": d["file"],
            "size_bytes": d["size_bytes"],
            "sha256": d["sha256"],
        }
        existing.append(item)
        new_items.append(item)
        next_id += 1

    (RES / "manifest_v3_raw.json").write_text(json.dumps(existing, indent=2))
    print(f"TOTAL RAW CLIPS: {len(existing)}", flush=True)
    for i in range(0, len(new_items), 20):
        part = 4 + i // 20
        make_sheet(new_items[i : i + 20], RES / f"contact_sheet_v3_part{part}.jpg")


if __name__ == "__main__":
    main()
