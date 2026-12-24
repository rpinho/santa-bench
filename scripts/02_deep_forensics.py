#!/usr/bin/env python3
"""Deep deterministic CV + Aerospace Forensics Audit for 'Is Santa Claus Real?'.
Expands the clip corpus to 8 viral CCTV/Ring/dashcam Santa clips and runs:
1. True IR monochrome channel audit (HSV saturation + RGB channel spread)
2. Full-frame consecutive & 60-sample splice/jump-cut detection
3. Pixel-level OSD clock freeze audit (specifically Clip 3's 11:52:17 PM clock)
4. YOLOv8-pose human vs CGI detection audit
5. Aerospace hypersonic & thermodynamic physics audit (primary + sensitivity bounds)
"""
from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLO

BASE = Path(".")
CLIPS = BASE / "clips"
RES = BASE / "results"
FRAMES = RES / "evidence_frames"
FRAMES.mkdir(parents=True, exist_ok=True)

YTDLP = "yt-dlp"

# Load existing 6 clips
orig = json.loads((RES / "santa_forensics.json").read_text())
manifest = [
    {
        "id": c["id"],
        "video_id": c["video_id"],
        "url": c["url"],
        "title": c["title"],
        "duration": c["duration"],
        "file": c["file"],
        "size_bytes": c["size_bytes"],
    }
    for c in orig["clips"]
]
seen_ids = {c["video_id"] for c in manifest}

# Expand to 8 clips with 2 more CCTV / Ring doorbell Santa clips
extra_queries = [
    "Santa Claus caught on Ring doorbell camera",
    "Santa caught on home security camera living room",
]
for q in extra_queries:
    if len(manifest) >= 8:
        break
    print(f"Searching extra clips: {q}", flush=True)
    try:
        raw = subprocess.check_output(
            [YTDLP, "--dump-json", "--flat-playlist", f"ytsearch8:{q}"],
            text=True,
            timeout=45,
        )
    except Exception as e:
        print(f"  search error: {e}", flush=True)
        continue
    for line in raw.strip().splitlines():
        if len(manifest) >= 8:
            break
        if not line.strip():
            continue
        e = json.loads(line)
        vid = e.get("id")
        dur = e.get("duration") or 0
        if not vid or vid in seen_ids or not (8 <= dur <= 75):
            continue
        seen_ids.add(vid)
        idx = len(manifest) + 1
        out_tpl = str(CLIPS / f"santa_{idx}.%(ext)s")
        url = f"https://www.youtube.com/watch?v={vid}"
        r = subprocess.run(
            [
                YTDLP,
                "--js-runtimes",
                "node",
                "--remote-components",
                "ejs:github",
                "-f",
                "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]/18",
                "--merge-output-format",
                "mp4",
                "-o",
                out_tpl,
                "--no-playlist",
                "--max-filesize",
                "25M",
                url,
            ],
            capture_output=True,
            text=True,
            timeout=75,
        )
        mp4 = CLIPS / f"santa_{idx}.mp4"
        if r.returncode == 0 and mp4.exists() and mp4.stat().st_size > 50_000:
            manifest.append(
                {
                    "id": idx,
                    "video_id": vid,
                    "url": url,
                    "title": e.get("title", ""),
                    "duration": dur,
                    "file": str(mp4),
                    "size_bytes": mp4.stat().st_size,
                }
            )
            print(
                f"  OK santa_{idx}: {mp4.stat().st_size/1e6:.2f} MB ({dur}s) - {e.get('title','')[:60]}",
                flush=True,
            )

model = YOLO("yolov8n-pose.pt")
forensics = []
contact_rows = []

for item in manifest:
    cap = cv2.VideoCapture(item["file"])
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    full_diffs = []
    sample_diffs = []
    sat_vals = []
    rgb_spreads = []
    pose_heights = []
    person_frames = 0
    sampled_total = 0

    prev_gray_full = None
    prev_gray_samp = None
    step = max(1, total // 60)
    sample_vis = []

    # For Clip 3, also track top-right OSD clock box pixels
    clock_diffs = []
    prev_clock = None

    fidx = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        if prev_gray_full is not None:
            full_diffs.append(float(np.abs(gray.astype(np.float32) - prev_gray_full.astype(np.float32)).mean()))
        prev_gray_full = gray

        # Clip 3 top-right OSD clock region (y: 0..42, x: int(w*0.60)..w)
        if item["id"] == 3:
            roi = gray[0:42, int(w * 0.60) : w]
            if prev_clock is not None:
                clock_diffs.append(float(np.abs(roi.astype(np.float32) - prev_clock.astype(np.float32)).mean()))
            prev_clock = roi

        if fidx % step == 0:
            sampled_total += 1
            if prev_gray_samp is not None:
                sample_diffs.append(float(np.abs(gray.astype(np.float32) - prev_gray_samp.astype(np.float32)).mean()))
            prev_gray_samp = gray

            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            sat_vals.append(float(hsv[:, :, 1].mean()))
            b, g, r = (
                frame[:, :, 0].astype(np.float32),
                frame[:, :, 1].astype(np.float32),
                frame[:, :, 2].astype(np.float32),
            )
            rgb_spreads.append(float((np.abs(r - g) + np.abs(g - b) + np.abs(r - b)).mean() / 3.0))

            res = model.predict(frame, verbose=False, conf=0.35, imgsz=640)
            has_person = bool(res and res[0].boxes is not None and len(res[0].boxes) > 0)
            if has_person:
                person_frames += 1
                boxes = res[0].boxes.xyxy.cpu().numpy()
                bh = float(max(b[3] - b[1] for b in boxes)) / max(1, h)
                pose_heights.append(bh)

            # Collect 4 representative frames per clip for contact sheet
            if len(sample_vis) < 4 and fidx >= int(total * (0.15 + 0.2 * len(sample_vis))):
                vis = res[0].plot() if has_person else frame.copy()
                vis = cv2.resize(vis, (320, 180))
                cv2.putText(
                    vis,
                    f"C{item['id']} f={fidx} ({fidx/fps:.1f}s)",
                    (6, 18),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (0, 255, 255),
                    2,
                )
                sample_vis.append(vis)

        fidx += 1
    cap.release()

    # Ensure 4 tiles for contact row
    while len(sample_vis) < 4 and sample_vis:
        sample_vis.append(sample_vis[-1].copy())
    if len(sample_vis) == 4:
        contact_rows.append(np.hstack(sample_vis))

    med_samp = float(np.median(sample_diffs)) if sample_diffs else 1.0
    max_samp = float(np.max(sample_diffs)) if sample_diffs else 0.0
    samp_splice_ratio = round(max_samp / max(0.2, med_samp), 2)

    full_arr = np.array(full_diffs, dtype=np.float64) if full_diffs else np.array([0.0])
    med_full = float(np.median(full_arr))
    max_full = float(np.max(full_arr))
    max_full_frame = int(np.argmax(full_arr)) + 1
    full_splice_ratio = round(max_full / max(0.1, med_full), 2)

    mean_sat = round(float(np.mean(sat_vals)), 1) if sat_vals else 0.0
    mean_rgb_spread = round(float(np.mean(rgb_spreads)), 2) if rgb_spreads else 0.0
    # True IR night vision is monochrome: HSV sat < 12 and RGB channel spread < 2.0
    true_ir = bool(mean_sat < 12.0 and mean_rgb_spread < 2.0)

    rec = {
        **item,
        "resolution": f"{w}x{h}",
        "fps": round(fps, 1),
        "total_frames": fidx,
        "mean_hsv_saturation": mean_sat,
        "mean_rgb_channel_spread": mean_rgb_spread,
        "true_ir_monochrome": true_ir,
        "sample_splice_jump_ratio": samp_splice_ratio,
        "full_frame_med_diff": round(med_full, 4),
        "full_frame_max_diff": round(max_full, 2),
        "full_frame_splice_ratio": full_splice_ratio,
        "max_cut_frame": max_full_frame,
        "max_cut_time_s": round(max_full_frame / fps, 2),
        "splice_cut_detected": bool(samp_splice_ratio > 6.0),
        "sampled_frames": sampled_total,
        "person_detected_frames": person_frames,
        "median_subject_height_ratio": round(float(np.median(pose_heights)), 3) if pose_heights else 0.0,
    }

    if item["id"] == 3 and clock_diffs:
        cd = np.array(clock_diffs)
        # Longest run of near-zero diff in clock ROI (< 0.5 gray level mean diff)
        frozen_mask = cd < 0.5
        best_run = 0
        best_start = 0
        cur_run = 0
        cur_start = 0
        for i, flag in enumerate(frozen_mask):
            if flag:
                if cur_run == 0:
                    cur_start = i
                cur_run += 1
                if cur_run > best_run:
                    best_run = cur_run
                    best_start = cur_start
            else:
                cur_run = 0
        rec["osd_clock_audit"] = {
            "roi": f"y=0..42, x={int(w*0.60)}..{w}",
            "mean_clock_roi_diff": round(float(cd.mean()), 4),
            "median_clock_roi_diff": round(float(np.median(cd)), 4),
            "pct_frames_frozen_lt_0_5": round(float(frozen_mask.mean() * 100.0), 2),
            "longest_frozen_run_frames": int(best_run),
            "longest_frozen_run_seconds": round(best_run / fps, 2),
            "longest_frozen_start_frame": int(best_start),
            "longest_frozen_end_frame": int(best_start + best_run),
        }

    forensics.append(rec)
    print(
        f"Clip {item['id']}: {w}x{h} @{fps:.1f}fps | sat={mean_sat} rgb_spread={mean_rgb_spread} IR={true_ir} | "
        f"samp_splice={samp_splice_ratio}x full_splice={full_splice_ratio}x (f={max_full_frame}) | persons={person_frames}/{sampled_total}",
        flush=True,
    )

if contact_rows:
    cv2.imwrite(
        str(RES / "santa_forensics_contact_v2.jpg"),
        np.vstack(contact_rows),
        [int(cv2.IMWRITE_JPEG_QUALITY), 90],
    )

# Extract key high-res evidence frames for the 2x Retina plate and video
def save_frame(clip_path: str, frame_idx: int, out_path: Path, yolo_overlay: bool = False):
    cap = cv2.VideoCapture(clip_path)
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
    ret, frame = cap.read()
    cap.release()
    if ret:
        if yolo_overlay:
            res = model.predict(frame, verbose=False, conf=0.35, imgsz=640)
            if res:
                frame = res[0].plot()
        cv2.imwrite(str(out_path), frame)
        return True
    return False

clip_map = {c["id"]: c for c in forensics}
# Clip 3: before splice cut (f=958), after splice cut (f=960), and frozen clock frame (f=1064)
save_frame(clip_map[3]["file"], 958, FRAMES / "clip3_before_cut_f958.png")
save_frame(clip_map[3]["file"], 960, FRAMES / "clip3_after_cut_f960.png")
save_frame(clip_map[3]["file"], 1064, FRAMES / "clip3_frozen_clock_f1064.png")
# Zoomed crop of Clip 3 frozen clock at f=960 and f=1064 (3.47s apart!)
for f_i, tag in [(960, "t32_0s"), (1064, "t35_5s"), (1200, "t40_0s")]:
    cap = cv2.VideoCapture(clip_map[3]["file"])
    cap.set(cv2.CAP_PROP_POS_FRAMES, f_i)
    ret, fr = cap.read()
    cap.release()
    if ret:
        h3, w3 = fr.shape[:2]
        crop = fr[0:48, int(w3 * 0.58) : w3]
        cv2.imwrite(str(FRAMES / f"clip3_clock_crop_{tag}.png"), crop)

# Clip 4: RingTV full-color Santa with YOLO pose
save_frame(clip_map[4]["file"], 36, FRAMES / "clip4_ring_santa_f36.png", yolo_overlay=True)
# Clip 5: Dashcam CGI sleigh with YOLO (detects sidewalk pedestrian, ignores sleigh!)
save_frame(clip_map[5]["file"], 108, FRAMES / "clip5_cgi_sleigh_f108.png", yolo_overlay=True)

# Aerospace & Thermodynamics Audit (deterministic, reproducible formulas)
def calc_aerospace(households: int, hop_km: float = 0.8, window_hours: float = 31.0, payload_kg_per_house: float = 2.0):
    window_s = window_hours * 3600.0
    total_path_km = households * hop_km
    speed_km_s = total_path_km / window_s
    speed_m_s = speed_km_s * 1000.0
    c_km_s = 299792.458
    c_sound_m_s = 343.0  # sea level 20 C
    mach = speed_m_s / c_sound_m_s
    pct_c = (speed_km_s / c_km_s) * 100.0
    payload_kg = households * payload_kg_per_house
    payload_tons = payload_kg / 1000.0
    ke_j = 0.5 * payload_kg * (speed_m_s ** 2)
    megatons_tnt = ke_j / 4.184e15  # 1 Mt TNT = 4.184e15 J
    # Sea-level aerodynamic drag power P = 0.5 * rho * Cd * A * v^3 (rho=1.225 kg/m^3, Cd=1.0, A=10 m^2)
    drag_power_w = 0.5 * 1.225 * 1.0 * 10.0 * (speed_m_s ** 3)
    # Approximate ideal-gas stagnation temperature (upper bound before dissociation/ionization): T0 = T_inf * (1 + 0.2 * M^2)
    stagnation_temp_k_ideal = 273.15 * (1.0 + 0.2 * (mach ** 2))
    return {
        "households": households,
        "mean_hop_km": hop_km,
        "delivery_window_hours": window_hours,
        "delivery_window_seconds": int(window_s),
        "total_path_km": int(total_path_km),
        "visits_per_second": round(households / window_s, 1),
        "microseconds_per_house": round((window_s / households) * 1e6, 1),
        "required_speed_km_s": round(speed_km_s, 1),
        "mach_number_sea_level": round(mach, 0),
        "pct_speed_of_light": round(pct_c, 2),
        "payload_metric_tons": int(payload_tons),
        "nimitz_carriers_equiv": round(payload_tons / 100_000.0, 1),
        "kinetic_energy_joules": float(f"{ke_j:.3e}"),
        "kinetic_energy_megatons_tnt": round(megatons_tnt, 0),
        "drag_power_watts_sea_level": float(f"{drag_power_w:.3e}"),
        "ideal_stagnation_temp_k": float(f"{stagnation_temp_k_ideal:.3e}"),
    }

aerospace = {
    "primary_800m_0_8km": calc_aerospace(800_000_000, 0.8, 31.0, 2.0),
    "alt_700m_0_8km": calc_aerospace(700_000_000, 0.8, 31.0, 2.0),
    "lower_bound_100m_0_5km": calc_aerospace(100_000_000, 0.5, 31.0, 2.0),
}

summary = {
    "n_clips": len(forensics),
    "true_ir_monochrome_count": sum(1 for c in forensics if c["true_ir_monochrome"]),
    "splice_cut_detected_count": sum(1 for c in forensics if c["splice_cut_detected"]),
    "clips": forensics,
    "aerospace": aerospace,
}
(RES / "santa_forensics_v2.json").write_text(json.dumps(summary, indent=2))
print("SAVED santa_forensics_v2.json", flush=True)
