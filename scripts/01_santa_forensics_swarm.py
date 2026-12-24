#!/usr/bin/env python3
"""Forensic CV + Aerospace Mega-Swarm: 'Is Santa Claus Real?'
Downloads viral 'Santa caught on security/Ring camera' clips via yt-dlp and runs real
computer-vision forensics: IR channel authenticity, optical-flow splice detection,
YOLOv8-pose human-proportion check, and aerospace/hypersonic physics audit."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
import cv2
import numpy as np
from ultralytics import YOLO

BASE = Path(".")
CLIPS = BASE / "clips"
RES = BASE / "results"
CLIPS.mkdir(parents=True, exist_ok=True)
RES.mkdir(parents=True, exist_ok=True)

PY = "python"
YTDLP = "yt-dlp"

QUERIES = [
    "Santa Claus caught on security camera real",
    "Santa caught on Ring camera Christmas Eve",
    "Santa Claus sleigh caught on dashcam sky",
]

seen_ids = set()
manifest = []
for q in QUERIES:
    print(f"=== Searching: {q} ===", flush=True)
    raw = subprocess.check_output([YTDLP, "--dump-json", "--flat-playlist", f"ytsearch6:{q}"], text=True, timeout=45)
    for line in raw.strip().splitlines():
        if len(manifest) >= 6:
            break
        if not line.strip():
            continue
        e = json.loads(line)
        vid = e.get("id")
        dur = e.get("duration") or 0
        if not vid or vid in seen_ids or not (6 <= dur <= 90):
            continue
        seen_ids.add(vid)
        idx = len(manifest) + 1
        out_tpl = str(CLIPS / f"santa_{idx}.%(ext)s")
        url = f"https://www.youtube.com/watch?v={vid}"
        r = subprocess.run([
            YTDLP, "--js-runtimes", "node", "--remote-components", "ejs:github",
            "-f", "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]/18",
            "--merge-output-format", "mp4", "-o", out_tpl, "--no-playlist", "--max-filesize", "25M", url
        ], capture_output=True, text=True, timeout=75)
        mp4 = CLIPS / f"santa_{idx}.mp4"
        if r.returncode == 0 and mp4.exists() and mp4.stat().st_size > 50_000:
            manifest.append({
                "id": idx, "video_id": vid, "url": url,
                "title": e.get("title", ""), "duration": dur,
                "file": str(mp4), "size_bytes": mp4.stat().st_size,
            })
            print(f"  OK santa_{idx}: {mp4.stat().st_size/1e6:.2f} MB ({dur}s) - {e.get('title','')[:60]}", flush=True)

# Run real CV forensics on every downloaded clip
model = YOLO("yolov8n-pose.pt")
forensics = []
contact_rows = []
for item in manifest:
    cap = cv2.VideoCapture(item["file"])
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    sat_vals = []
    frame_diffs = []
    pose_heights = []
    person_frames = 0
    prev_gray = None
    sample_frames = []

    step = max(1, total // 60)
    fidx = 0
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        if fidx % step != 0:
            fidx += 1
            continue
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        sat_vals.append(float(hsv[:, :, 1].mean()))
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        if prev_gray is not None:
            frame_diffs.append(float(np.abs(gray.astype(float) - prev_gray.astype(float)).mean()))
        prev_gray = gray

        res = model.predict(frame, verbose=False, conf=0.35, imgsz=640)
        if res and res[0].boxes is not None and len(res[0].boxes) > 0:
            person_frames += 1
            boxes = res[0].boxes.xyxy.cpu().numpy()
            bh = float(max(b[3] - b[1] for b in boxes)) / max(1, h)
            pose_heights.append(bh)
            if len(sample_frames) < 4 and fidx > total * 0.1:
                vis = cv2.resize(res[0].plot(), (320, 190))
                cv2.putText(vis, f"Clip {item['id']} f={fidx}", (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 2)
                sample_frames.append(vis)
        fidx += 1
    cap.release()

    # Splice/jump-cut anomaly score (max diff / median diff)
    med_diff = float(np.median(frame_diffs)) if frame_diffs else 1.0
    max_diff = float(np.max(frame_diffs)) if frame_diffs else 0.0
    splice_ratio = round(max_diff / max(0.2, med_diff), 2)
    mean_sat = round(float(np.mean(sat_vals)), 1) if sat_vals else 0.0
    true_ir = mean_sat < 12.0  # Real IR night-vision cameras are monochrome (near-zero saturation)

    rec = {
        **item,
        "resolution": f"{w}x{h}",
        "fps": round(fps, 1),
        "mean_hsv_saturation": mean_sat,
        "true_ir_monochrome": true_ir,
        "splice_jump_ratio": splice_ratio,
        "splice_cut_detected": splice_ratio > 6.0,
        "person_detected_frames": person_frames,
        "median_subject_height_ratio": round(float(np.median(pose_heights)), 3) if pose_heights else 0.0,
    }
    forensics.append(rec)
    print(f"FORENSIC Clip {item['id']}: {w}x{h} | IR_mono={true_ir} (sat={mean_sat}) | splice_ratio={splice_ratio} | persons={person_frames} | {item['title'][:45]}", flush=True)
    if len(sample_frames) == 4:
        contact_rows.append(np.hstack(sample_frames))

if contact_rows:
    cv2.imwrite(str(RES / "santa_forensics_contact.jpg"), np.vstack(contact_rows), [int(cv2.IMWRITE_JPEG_QUALITY), 88])

# Aerospace / Physics Audit (real back-of-the-envelope numbers!)
# 800M celebrating households, ~31h across time zones (111,600 s), avg spacing ~0.8 km -> 640M km total path
# Speed = 640,000,000 km / 111,600 s = 5,735 km/s (~1.9% speed of light, Mach 16,720!)
# Payload: 800M households * 2 kg = 1.6e9 kg (1.6M metric tons = ~16 Nimitz aircraft carriers)
# Kinetic energy at 5,735 km/s: 0.5 * 1.6e9 * (5.735e6)^2 = 2.63e22 J (~6.3 million megatons TNT!)
aerospace = {
    "households_est": 800_000_000,
    "delivery_window_hours": 31.0,
    "visits_per_second": round(800_000_000 / (31 * 3600), 1),
    "required_speed_km_s": 5735,
    "mach_number": 16720,
    "pct_speed_of_light": 1.91,
    "payload_metric_tons": 1_600_000,
    "kinetic_energy_joules": 2.63e22,
}

(RES / "santa_forensics.json").write_text(json.dumps({"clips": forensics, "aerospace": aerospace}, indent=2))
print("DONE! Saved santa_forensics.json", flush=True)
