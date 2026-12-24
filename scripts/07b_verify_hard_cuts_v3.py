#!/usr/bin/env python3
"""Referee-clean v3c (idempotent): structural hard-cut detector (abs_gray_diff >= 15.0,
adj_pearson_corr < 0.85, ratio > 10.0x) PLUS recorded manual review excluding 5
lighting/IR-mode/handheld-swing false positives (IDs 1, 28, 40, 45, 54) -> 14/57 (24.6%).
Safe to re-run idempotently without clobbering peak_to_median_change_gt10x."""
from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np

BASE = Path(".")
RES = BASE / "results"

# Recorded manual review exclusions from automated abrupt-change candidates (19 -> 14):
MANUAL_CUT_EXCLUSIONS = {
    1: "Handheld first-person camera swing / motion blur (no confirmed edit frame)",
    28: "Fixed living-room view; lamp turns on then off (background aligned within 1 px)",
    40: "Fixed living-room view; lights flash while OSD clock advances continuously",
    45: "Fixed view; camera switches between IR night mode and color mode (clock runs normally)",
    54: "Fixed living-room view; room lights flash (background aligned within 1 px)",
}


def main():
    data = json.loads((RES / "santa_forensics_v3.json").read_text())
    clips = data["clips"]

    auto_candidates = []
    verified_cuts = []
    for c in clips:
        cap = cv2.VideoCapture(c["file"])
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
        prev = None
        diffs = []
        corrs = []
        while True:
            ret, fr = cap.read()
            if not ret:
                break
            g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
            gs = cv2.resize(g, (160, 90), interpolation=cv2.INTER_AREA).astype(np.float32)
            if prev is not None:
                diff = float(np.abs(gs - prev).mean())
                diffs.append(diff)
                a = gs.ravel() - gs.mean()
                b = prev.ravel() - prev.mean()
                denom = float(np.linalg.norm(a) * np.linalg.norm(b))
                corr = float(np.dot(a, b) / denom) if denom > 1e-6 else 1.0
                corrs.append(corr)
            prev = gs
        cap.release()

        diffs_arr = np.array(diffs, dtype=np.float64)
        corrs_arr = np.array(corrs, dtype=np.float64)
        med = float(np.median(diffs_arr)) if len(diffs_arr) else 0.0
        ratio_arr = diffs_arr / max(0.1, med)
        cut_mask = (diffs_arr >= 15.0) & (corrs_arr < 0.85) & (ratio_arr > 10.0)
        n_cuts = int(cut_mask.sum())
        min_corr = round(float(corrs_arr.min()), 4) if len(corrs_arr) else 1.0

        if n_cuts > 0:
            cut_indices = np.where(cut_mask)[0]
            best_i = int(cut_indices[np.argmax(diffs_arr[cut_indices])])
        else:
            best_i = int(np.argmax(diffs_arr)) if len(diffs_arr) else 0

        # Idempotent preservation of peak_to_median_change_gt10x
        if "peak_to_median_change_gt10x" not in c:
            c["peak_to_median_change_gt10x"] = bool(c.pop("hard_splice_cut_gt10x", c["full_frame_splice_ratio"] > 10.0))
        else:
            c.pop("hard_splice_cut_gt10x", None)

        auto_flag = bool(n_cuts > 0)
        excl_reason = MANUAL_CUT_EXCLUSIONS.get(c["id"])
        verified_flag = bool(auto_flag and excl_reason is None)

        c["min_adjacent_frame_corr"] = min_corr
        c["abrupt_frame_change_candidate"] = auto_flag
        c["manual_cut_exclusion_reason"] = excl_reason
        c["verified_hard_cut_detected"] = verified_flag
        c["verified_hard_cut_count"] = n_cuts if verified_flag else 0
        c["verified_hard_cut_frame"] = best_i + 1
        c["verified_hard_cut_time_s"] = round((best_i + 1) / fps, 3)
        c["verified_hard_cut_diff"] = round(float(diffs_arr[best_i]), 2) if len(diffs_arr) else 0.0
        c["verified_hard_cut_corr"] = round(float(corrs_arr[best_i]), 4) if len(corrs_arr) else 1.0
        c["sustained_person_pose_ge5_frames"] = bool(c["person_detected_frames"] >= 5)

        if auto_flag:
            auto_candidates.append(c)
        if verified_flag:
            verified_cuts.append(c)

    n = len(clips)
    vc = len(verified_cuts)
    sustained_pose = sum(1 for c in clips if c["sustained_person_pose_ge5_frames"])
    ir_sustained_pose = sum(1 for c in clips if c["meets_monochrome_ir_criteria"] and c["sustained_person_pose_ge5_frames"])
    peak10_cnt = sum(1 for c in clips if c["peak_to_median_change_gt10x"])

    data["abrupt_frame_change_candidate_count"] = len(auto_candidates)
    data["manual_cut_exclusions"] = {str(k): v for k, v in MANUAL_CUT_EXCLUSIONS.items()}
    data["verified_hard_cut_count"] = vc
    data["verified_hard_cut_pct"] = round(100.0 * vc / n, 1)
    data["verified_hard_cut_ids"] = [c["id"] for c in verified_cuts]
    data["verified_hard_cut_criterion"] = (
        "abs_gray_diff >= 15.0 AND adj_pearson_corr < 0.85 AND ratio_to_median > 10.0x, "
        "followed by manual review removing 5 lighting/IR-mode/handheld false positives (IDs 1, 28, 40, 45, 54)"
    )
    data["peak_to_median_change_gt10x_count"] = peak10_cnt
    data["peak_to_median_change_gt10x_pct"] = round(100.0 * peak10_cnt / n, 1)
    data.pop("hard_splice_cut_gt10x_count", None)
    data.pop("hard_splice_cut_gt10x_pct", None)
    data["sustained_person_pose_ge5_count"] = sustained_pose
    data["sustained_person_pose_ge5_pct"] = round(100.0 * sustained_pose / n, 1)
    data["ir_clips_with_sustained_pose_ge5_count"] = ir_sustained_pose
    data["ir_criterion_note"] = (
        "Near-monochrome pixel criteria (HSV sat < 12.0 & RGB channel spread < 2.0); "
        "pixel stats alone cannot distinguish native IR capture from grayscale filters."
    )
    data["top_verified_hard_cuts"] = [
        {
            "id": c["id"],
            "video_id": c["video_id"],
            "title": c["title"],
            "diff": c["verified_hard_cut_diff"],
            "corr": c["verified_hard_cut_corr"],
            "time_s": c["verified_hard_cut_time_s"],
            "full_frame_splice_ratio": c["full_frame_splice_ratio"],
        }
        for c in sorted(verified_cuts, key=lambda x: x["verified_hard_cut_diff"], reverse=True)[:10]
    ]

    (RES / "santa_forensics_v3.json").write_text(json.dumps(data, indent=2))
    print(f"V3C IDEMPOTENT SUMMARY (N={n}): IR_near_mono={data['meets_monochrome_ir_count']}/{n}, "
          f"verified_hard_cuts={vc}/{n} ({data['verified_hard_cut_pct']}%, ids={data['verified_hard_cut_ids']}), "
          f"peak10x={peak10_cnt}/{n}, pose_ge5={sustained_pose}/{n} (IR_pose={ir_sustained_pose}/{data['meets_monochrome_ir_count']})", flush=True)


if __name__ == "__main__":
    main()
