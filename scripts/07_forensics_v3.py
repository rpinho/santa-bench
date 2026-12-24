#!/usr/bin/env python3
"""Deterministic CV + Aerospace Forensics Audit v3 (N=57 visually QC'd Santa clips).
Runs IR monochrome check, full-frame (>10x) & sampled (>6x) splice-cut detection,
frozen OSD timestamp / corner-region static check, YOLOv8n-pose human-proportion check,
and aerospace hypersonic thermodynamics. Saves results/santa_forensics_v3.json."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLO

BASE = Path(".")
RES = BASE / "results"

# 25 clips excluded during visual contact-sheet QC (off-topic police chases, promos, ads, cartoons, duplicate)
EXCLUDED_VIDS = {
    # Wave 1 exclusions (14)
    "LqTyeUQgC6g": "Florida motorcycle police chase",
    "vQRCqzsQWu8": "Police car traffic clip",
    "MpiXdxdQmGw": "ARMA 3 video game footage",
    "7lwmIroneOc": "Spam nutrition-label ad splice",
    "rCNSGkd5x18": "Motorcycle police chase",
    "Wi1XMUIXrOk": "Motorcycle police chase",
    "dMp-Gqg4Zbg": "SantaCamAI.top app promo",
    "j7oX_zx9Yr8": "Kid talking-head interview",
    "eA0tDm_stT0": "Official channel promo",
    "-wmw7QZHAOo": "App promo slides",
    "b7Am9E4Lh5U": "NocheCam app promo",
    "uoRSKQFPhMc": "Track Santa LIVE globe graphic",
    "pPJt9r3RYpQ": "MagicVisitor app promo with pricing",
    "9lBHTDkLu18": "Protection 1 commercial",
    # Wave 2 exclusions (11)
    "caCVPv0Q3Mg": "Blink commercial advertisement",
    "cNd9Diet-fo": "Handheld family skit (not CCTV/security cam)",
    "uUArQm_XH9s": "Mostly talking-head commentary",
    "gkzI8d6Pun4": "Elf blocking camera (no Santa)",
    "vuTN_aGMrdU": "Raxa Security ad with title cards",
    "fzGrG0YRlbg": "Kids watching phone skit",
    "0UCcnENksFM": "Real burglary suspect crime clip",
    "BXT19Sqcd7w": "2D cartoon animation",
    "x1KOH5gDQFs": "Wyze Merry Christmas greeting card",
    "N8hoDju3dnI": "Visual duplicate of n1YYyCzthac",
    "pnLviSLZFSI": "Wyze Merry Christmas greeting card",
}


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def calc_aerospace(households: int, hop_km: float = 0.8, window_hours: float = 31.0, payload_kg_per_house: float = 2.0):
    window_s = window_hours * 3600.0
    total_path_km = households * hop_km
    speed_km_s = total_path_km / window_s
    speed_m_s = speed_km_s * 1000.0
    c_km_s = 299792.458
    c_sound_m_s = 343.0
    mach = speed_m_s / c_sound_m_s
    pct_c = (speed_km_s / c_km_s) * 100.0
    payload_kg = households * payload_kg_per_house
    payload_tons = payload_kg / 1000.0
    ke_j = 0.5 * payload_kg * (speed_m_s ** 2)
    megatons_tnt = ke_j / 4.184e15
    drag_power_w = 0.5 * 1.225 * 1.0 * 10.0 * (speed_m_s ** 3)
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
        "drag_power_watts_extrapolation": float(f"{drag_power_w:.3e}"),
        "model_notes": "Conditional single-route zero-dwell estimate at c_s=343 m/s (20 C); drag power is a formal continuum extrapolation (real-gas dissociation/ionization dominates above Mach 5).",
    }


def main():
    raw_manifest = json.loads((RES / "manifest_v3_raw.json").read_text())
    clean_manifest = []
    for item in raw_manifest:
        if item["video_id"] in EXCLUDED_VIDS:
            continue
        clean_manifest.append(item)

    # Re-index cleanly 1..N (preserving original IDs 1..7 at the front!)
    for idx, item in enumerate(clean_manifest, start=1):
        item["id"] = idx

    print(f"Running deterministic forensic suite on N={len(clean_manifest)} verified clips...", flush=True)
    model = YOLO("yolov8n-pose.pt")
    forensics = []

    for item in clean_manifest:
        fpath = Path(item["file"])
        cap = cv2.VideoCapture(str(fpath))
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        full_diffs, sample_diffs, sat_vals, rgb_spreads, pose_heights = [], [], [], [], []
        person_frames = 0
        sampled_total = 0
        prev_gray_full = None
        prev_gray_samp = None
        step = max(1, total // 45)  # ~45 sampled frames per clip for fast, consistent pose + color audit

        # Clip 3 hero OSD clock check
        is_clip3 = item["video_id"] == "aqchid6O_HY"
        clock_diffs_tight = []
        prev_clock_tight = None
        cam03_ref_wide = None
        cam03_wide_diffs = []

        # Generic corner static-region detector (top-right and bottom-right 8%x30% strips)
        prev_tr = None
        prev_br = None
        tr_static_run = 0
        tr_max_run = 0
        br_static_run = 0
        br_max_run = 0
        tr_has_edges = False
        br_has_edges = False

        fidx = 0
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            if prev_gray_full is not None:
                full_diffs.append(float(np.abs(gray.astype(np.float32) - prev_gray_full.astype(np.float32)).mean()))
            prev_gray_full = gray

            # Generic OSD corner checks (top-right and bottom-right)
            tr = gray[0 : max(12, int(h * 0.08)), int(w * 0.65) : w]
            br = gray[int(h * 0.92) : h, int(w * 0.65) : w]
            if fidx == total // 2:
                tr_has_edges = bool(float(cv2.Canny(tr, 80, 160).mean()) > 8.0)
                br_has_edges = bool(float(cv2.Canny(br, 80, 160).mean()) > 8.0)
            if prev_tr is not None:
                d_tr = float(np.abs(tr.astype(np.float32) - prev_tr.astype(np.float32)).mean())
                if d_tr < 0.35:
                    tr_static_run += 1
                    tr_max_run = max(tr_max_run, tr_static_run)
                else:
                    tr_static_run = 0
                d_br = float(np.abs(br.astype(np.float32) - prev_br.astype(np.float32)).mean())
                if d_br < 0.35:
                    br_static_run += 1
                    br_max_run = max(br_max_run, br_static_run)
                else:
                    br_static_run = 0
            prev_tr = tr
            prev_br = br

            if is_clip3:
                roi_tight = gray[0:42, int(w * 0.60) : w]
                if prev_clock_tight is not None:
                    clock_diffs_tight.append(float(np.abs(roi_tight.astype(np.float32) - prev_clock_tight.astype(np.float32)).mean()))
                prev_clock_tight = roi_tight

                roi_wide = gray[0:48, int(w * 0.58) : w].astype(np.float32)
                if fidx == 959:
                    cam03_ref_wide = roi_wide
                if 959 <= fidx <= 1486 and cam03_ref_wide is not None:
                    cam03_wide_diffs.append(float(np.abs(roi_wide - cam03_ref_wide).mean()))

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
                if res and res[0].boxes is not None and len(res[0].boxes) > 0:
                    person_frames += 1
                    boxes = res[0].boxes.xyxy.cpu().numpy()
                    pose_heights.append(float(max(bx[3] - bx[1] for bx in boxes)) / max(1, h))
            fidx += 1
        cap.release()

        med_samp = float(np.median(sample_diffs)) if sample_diffs else 1.0
        max_samp = float(np.max(sample_diffs)) if sample_diffs else 0.0
        samp_splice_ratio = round(max_samp / max(0.2, med_samp), 2)

        full_arr = np.array(full_diffs, dtype=np.float64) if full_diffs else np.array([0.0])
        med_full = float(np.median(full_arr))
        max_full = float(np.max(full_arr))
        max_full_frame = int(np.argmax(full_arr)) + 1
        full_splice_ratio = round(max_full / max(0.1, med_full), 2)

        mean_sat = round(float(np.mean(sat_vals)), 1)
        mean_rgb_spread = round(float(np.mean(rgb_spreads)), 2)
        meets_monochrome_ir = bool(mean_sat < 12.0 and mean_rgb_spread < 2.0)

        # Static OSD candidate: high-edge corner (text/clock) frozen for >= 5.0 consecutive seconds
        static_corner_s = 0.0
        if tr_has_edges:
            static_corner_s = max(static_corner_s, tr_max_run / fps)
        if br_has_edges:
            static_corner_s = max(static_corner_s, br_max_run / fps)
        static_osd_flagged = bool(static_corner_s >= 5.0)

        rec = {
            "id": item["id"],
            "video_id": item["video_id"],
            "url": item["url"],
            "title": item["title"],
            "yt_duration_s": item["yt_duration_s"],
            "file": item["file"],
            "size_bytes": fpath.stat().st_size,
            "sha256": sha256_file(fpath),
            "measured_video_duration_s": round(fidx / fps, 3),
            "resolution": f"{w}x{h}",
            "fps": round(fps, 3),
            "total_frames": fidx,
            "mean_hsv_saturation": mean_sat,
            "mean_rgb_channel_spread": mean_rgb_spread,
            "meets_monochrome_ir_criteria": meets_monochrome_ir,
            "sample_splice_jump_ratio": samp_splice_ratio,
            "full_frame_med_diff": round(med_full, 4),
            "full_frame_max_diff": round(max_full, 2),
            "full_frame_splice_ratio": full_splice_ratio,
            "max_cut_frame": max_full_frame,
            "max_cut_time_s": round(max_full_frame / fps, 3),
            "hard_splice_cut_gt10x": bool(full_splice_ratio > 10.0),
            "sample_splice_cut_gt6x": bool(samp_splice_ratio > 6.0),
            "static_osd_corner_s": round(static_corner_s, 2),
            "static_osd_flagged": static_osd_flagged,
            "sampled_frames": sampled_total,
            "person_detected_frames": person_frames,
            "person_detected_any": bool(person_frames > 0),
            "median_subject_height_ratio": round(float(np.median(pose_heights)), 3) if pose_heights else 0.0,
        }

        if is_clip3:
            cd = np.array(clock_diffs_tight)
            rec["osd_clock_audit"] = {
                "tight_roi": f"y=0..42, x={int(w*0.60)}..{w}",
                "wide_evidence_roi": f"y=0..48, x={int(w*0.58)}..{w}",
                "mean_tight_roi_transition_diff": round(float(cd.mean()), 4),
                "median_tight_roi_transition_diff": round(float(np.median(cd)), 4),
                "pct_transitions_lt_0_5": round(float((cd < 0.5).mean() * 100.0), 2),
                "cam03_shot_start_frame": 959,
                "cam03_shot_end_frame": 1486,
                "cam03_stationary_frames": 528,
                "cam03_stationary_seconds": round(528 / fps, 2),
                "cam03_max_wide_roi_diff_from_f959": round(float(max(cam03_wide_diffs)), 3),
            }

        forensics.append(rec)
        print(
            f"  [{item['id']:02d}/{len(clean_manifest)}] {item['video_id']} | "
            f"IR={str(meets_monochrome_ir):5s} (sat={mean_sat:4.1f}, rgb={mean_rgb_spread:5.2f}) | "
            f"full_cut={full_splice_ratio:6.1f}x | osd_static={static_corner_s:4.1f}s | "
            f"pose={person_frames:2d}/{sampled_total:2d}",
            flush=True,
        )

    n = len(forensics)
    ir_count = sum(1 for c in forensics if c["meets_monochrome_ir_criteria"])
    non_ir_count = n - ir_count
    hard_splice_count = sum(1 for c in forensics if c["hard_splice_cut_gt10x"])
    samp_splice_count = sum(1 for c in forensics if c["sample_splice_cut_gt6x"])
    static_osd_count = sum(1 for c in forensics if c["static_osd_flagged"])
    pose_any_count = sum(1 for c in forensics if c["person_detected_any"])
    ir_with_human_pose = sum(1 for c in forensics if c["meets_monochrome_ir_criteria"] and c["person_detected_any"])

    top_splices = sorted(forensics, key=lambda c: c["full_frame_splice_ratio"], reverse=True)[:8]
    top_static_osd = sorted([c for c in forensics if c["static_osd_flagged"]], key=lambda c: c["static_osd_corner_s"], reverse=True)[:8]

    summary = {
        "n_clips": n,
        "raw_harvested_count": len(raw_manifest),
        "excluded_count": len(raw_manifest) - n,
        "excluded_clips": EXCLUDED_VIDS,
        "meets_monochrome_ir_count": ir_count,
        "non_ir_color_or_tinted_count": non_ir_count,
        "meets_monochrome_ir_pct": round(100.0 * ir_count / n, 1),
        "non_ir_pct": round(100.0 * non_ir_count / n, 1),
        "hard_splice_cut_gt10x_count": hard_splice_count,
        "hard_splice_cut_gt10x_pct": round(100.0 * hard_splice_count / n, 1),
        "sample_splice_cut_gt6x_count": samp_splice_count,
        "static_osd_flagged_count": static_osd_count,
        "person_detected_any_count": pose_any_count,
        "person_detected_any_pct": round(100.0 * pose_any_count / n, 1),
        "ir_clips_with_human_pose_count": ir_with_human_pose,
        "median_hsv_saturation": round(float(np.median([c["mean_hsv_saturation"] for c in forensics])), 1),
        "median_rgb_spread": round(float(np.median([c["mean_rgb_channel_spread"] for c in forensics])), 2),
        "top_splice_cuts": [
            {"id": c["id"], "video_id": c["video_id"], "title": c["title"], "full_frame_splice_ratio": c["full_frame_splice_ratio"], "max_cut_time_s": c["max_cut_time_s"]}
            for c in top_splices
        ],
        "top_static_osd": [
            {"id": c["id"], "video_id": c["video_id"], "title": c["title"], "static_osd_corner_s": c["static_osd_corner_s"]}
            for c in top_static_osd
        ],
        "clips": forensics,
        "aerospace": {
            "primary_800m_0_8km": calc_aerospace(800_000_000, 0.8, 31.0, 2.0),
            "alt_700m_0_8km": calc_aerospace(700_000_000, 0.8, 31.0, 2.0),
            "lower_bound_100m_0_5km": calc_aerospace(100_000_000, 0.5, 31.0, 2.0),
        },
    }
    (RES / "santa_forensics_v3.json").write_text(json.dumps(summary, indent=2))
    print("\n=== V3 AUDIT SUMMARY ===", flush=True)
    print(f"N clips:                 {n} (from {len(raw_manifest)} harvested, {len(raw_manifest)-n} excluded in visual QC)", flush=True)
    print(f"True IR monochrome:      {ir_count}/{n} ({summary['meets_monochrome_ir_pct']}%) | Non-IR color/tinted: {non_ir_count}/{n} ({summary['non_ir_pct']}%)", flush=True)
    print(f"Hard splice cut (>10x):  {hard_splice_count}/{n} ({summary['hard_splice_cut_gt10x_pct']}%)", flush=True)
    print(f"Sample splice (>6x):     {samp_splice_count}/{n}", flush=True)
    print(f"Static OSD corner (>=5s):{static_osd_count}/{n}", flush=True)
    print(f"YOLOv8-pose human:       {pose_any_count}/{n} ({summary['person_detected_any_pct']}%) | IR clips with human pose: {ir_with_human_pose}/{ir_count}", flush=True)


if __name__ == "__main__":
    main()
