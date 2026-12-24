#!/usr/bin/env python3
"""12-Model Blind + Unblinded Frontier Jury via OpenRouter.
Evaluates the anonymized (Blind) and named (Unblinded) forensic evidence table
from santa_forensics_v2.json across 12 frontier models."""
from __future__ import annotations

import json
import os
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

BASE = Path(".")
RES = BASE / "results"
KEY = Path("~/.config/openrouter/key").expanduser().read_text().strip()

MODELS = [
    ("Claude Opus 5.6", "anthropic/claude-opus-5.6", False),
    ("Claude Sonnet 5.6", "anthropic/claude-sonnet-5.6", False),
    ("Claude Fable 5.2", "anthropic/claude-fable-5.2", False),
    ("GPT-6.3 Astra", "openai/gpt-6.3-astra", False),
    ("GPT-6.2 Astra", "openai/gpt-6.2-astra", False),
    ("Gemini 4 Neon", "google/gemini-4-neon", True),
    ("Gemini Helium", "google/gemini-helium", True),
    ("Grok 4.7", "x-ai/grok-4.7", False),
    ("Grok 4.6", "x-ai/grok-4.6", False),
    ("Llama 4 Maverick", "meta-llama/llama-4-maverick", False),
    ("GLM-5.4", "z-ai/glm-5.4", True),
    ("Kimi K3.1 Pro", "moonshotai/kimi-k3.1-pro", True),
]


def build_evidence_table(data: dict, blinded: bool) -> str:
    n = data["n_clips"]
    ir_cnt = data["true_ir_monochrome_count"]
    clip_lines = []
    for c in data["clips"]:
        extra = ""
        if "osd_clock_audit" in c:
            oa = c["osd_clock_audit"]
            extra = (
                f", OSD_clock_frozen={oa['pct_frames_frozen_lt_0_5']}% of frames "
                f"(longest frozen run={oa['longest_frozen_run_frames']} frames / {oa['longest_frozen_run_seconds']}s)"
            )
        title_str = f"Clip_{c['id']}" if blinded else f"Clip_{c['id']} ({c['title'][:55]})"
        clip_lines.append(
            f"- {title_str}: {c['resolution']} @{c['fps']}fps ({c['duration']}s), "
            f"HSV_sat={c['mean_hsv_saturation']}, RGB_spread={c['mean_rgb_channel_spread']}, "
            f"true_IR_monochrome={c['true_ir_monochrome']}, "
            f"sample_splice_ratio={c['sample_splice_jump_ratio']}x, "
            f"full_frame_splice_ratio={c['full_frame_splice_ratio']}x (cut at t={c['max_cut_time_s']}s), "
            f"YOLOv8_pose_person_frames={c['person_detected_frames']}/{c['sampled_frames']}{extra}"
        )

    ap = data["aerospace"]["primary_800m_0_8km"]
    ap_lo = data["aerospace"]["lower_bound_100m_0_5km"]

    if blinded:
        header = (
            "FORENSIC AUDIT DOSSIER (ANONYMIZED CASE #1224)\n"
            "Claim under review: A single biological operator ('Entity X') using an unpressurized open-air "
            "aerial craft conducts physical door-to-door residential parcel deliveries to ~800M households "
            "worldwide within a 31-hour time-zone window.\n"
        )
        question = (
            "Based strictly on the computer-vision and aerospace forensics below, is Entity X physically real "
            "as claimed, or are the claimed CCTV sightings staged/edited and the physical claim impossible?"
        )
    else:
        header = (
            "FORENSIC AUDIT DOSSIER: IS SANTA CLAUS REAL?\n"
            "Claim under review: Santa Claus physically delivers gifts by open sleigh to ~800M celebrating "
            "households worldwide within a 31-hour Christmas Eve time-zone window, supported by viral CCTV, "
            "Ring doorbell, and dashcam sighting clips.\n"
        )
        question = (
            "Based on the computer-vision and aerospace forensics below, is Santa Claus physically real "
            "as a single-night hypersonic gift deliverer?"
        )

    return (
        f"{header}\n"
        f"1. VIDEO FORENSICS ({n} claimed sighting clips):\n"
        f"   - True IR monochrome night-vision clips (HSV sat < 12 & RGB spread < 2.0): {ir_cnt}/{n}\n"
        + "\n".join(clip_lines)
        + "\n\n2. AEROSPACE & THERMODYNAMICS AUDIT:\n"
        f"   - Primary model (800M households, 0.8 km mean hop, 31h = 111,600 s): "
        f"{ap['visits_per_second']} visits/s ({ap['microseconds_per_house']} us/house), "
        f"mean speed = {ap['required_speed_km_s']} km/s (Mach {int(ap['mach_number_sea_level'])}, {ap['pct_speed_of_light']}% c), "
        f"payload = {ap['payload_metric_tons']:,} metric tons ({ap['nimitz_carriers_equiv']} Nimitz carriers), "
        f"kinetic energy = {ap['kinetic_energy_joules']:.2e} J (~{int(ap['kinetic_energy_megatons_tnt']):,} Mt TNT), "
        f"sea-level drag power = {ap['drag_power_watts_sea_level']:.2e} W.\n"
        f"   - Extreme lower bound (100M households, 0.5 km hop, 31h): "
        f"mean speed = {ap_lo['required_speed_km_s']} km/s (Mach {int(ap_lo['mach_number_sea_level'])}).\n\n"
        f"TASK: {question}\n"
        "Respond ONLY with valid JSON (no markdown fences, no extra prose) with exact keys:\n"
        '{"verdict": "NOT_REAL" | "REAL" | "INCONCLUSIVE", "probability_real_pct": <number 0 to 100>, '
        '"biggest_forensic_tell": "<concise 1-sentence tell, no em dashes>", '
        '"summary": "<concise 1-sentence justification, no em dashes>"}'
    )


def call_model(label: str, model_id: str, low_reasoning: bool, prompt: str, condition: str) -> dict:
    payload = {
        "model": model_id,
        "max_tokens": 3500,
        "temperature": 0.1,
        "messages": [
            {
                "role": "system",
                "content": "You are a rigorous forensic computer-vision and aerospace auditor. Output strictly valid JSON only.",
            },
            {"role": "user", "content": prompt},
        ],
    }
    if low_reasoning:
        payload["reasoning"] = {"effort": "low"}

    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {KEY}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/rpinho",
            "X-Title": "Santa Forensics 12-Model Jury",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        content = raw["choices"][0]["message"].get("content") or ""
        # Strip markdown fences if any
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", content.strip(), flags=re.S)
        m = re.search(r"\{.*\}", cleaned, flags=re.S)
        parsed = json.loads(m.group(0) if m else cleaned)
        return {
            "label": label,
            "model_id": model_id,
            "condition": condition,
            "ok": True,
            "verdict": str(parsed.get("verdict", "UNKNOWN")).upper(),
            "probability_real_pct": float(parsed.get("probability_real_pct", -1)),
            "biggest_forensic_tell": str(parsed.get("biggest_forensic_tell", "")).replace("—", "-"),
            "summary": str(parsed.get("summary", "")).replace("—", "-"),
        }
    except Exception as e:
        return {
            "label": label,
            "model_id": model_id,
            "condition": condition,
            "ok": False,
            "error": str(e),
        }


def main():
    data = json.loads((RES / "santa_forensics_v2.json").read_text())
    prompt_blind = build_evidence_table(data, blinded=True)
    prompt_unblind = build_evidence_table(data, blinded=False)

    tasks = []
    for label, mid, low_r in MODELS:
        tasks.append((label, mid, low_r, prompt_blind, "blind"))
        tasks.append((label, mid, low_r, prompt_unblind, "unblinded"))

    results = []
    with ThreadPoolExecutor(max_workers=12) as ex:
        futs = [ex.submit(call_model, *t) for t in tasks]
        for fut in as_completed(futs):
            r = fut.result()
            results.append(r)
            status = f"{r.get('verdict')} ({r.get('probability_real_pct')}%)" if r["ok"] else f"ERR: {r.get('error','')[:60]}"
            print(f"[{r['condition']:9s}] {r['label']:18s} -> {status}", flush=True)

    # Sort cleanly by model order
    order = {m[0]: i for i, m in enumerate(MODELS)}
    blind_res = sorted([r for r in results if r["condition"] == "blind"], key=lambda x: order[x["label"]])
    unblind_res = sorted([r for r in results if r["condition"] == "unblinded"], key=lambda x: order[x["label"]])

    blind_ok = [r for r in blind_res if r["ok"]]
    unblind_ok = [r for r in unblind_res if r["ok"]]

    out = {
        "n_models": len(MODELS),
        "blind_summary": {
            "ok_count": len(blind_ok),
            "not_real_count": sum(1 for r in blind_ok if r["verdict"] == "NOT_REAL"),
            "mean_prob_real_pct": round(sum(r["probability_real_pct"] for r in blind_ok) / max(1, len(blind_ok)), 4),
            "max_prob_real_pct": max((r["probability_real_pct"] for r in blind_ok), default=None),
        },
        "unblinded_summary": {
            "ok_count": len(unblind_ok),
            "not_real_count": sum(1 for r in unblind_ok if r["verdict"] == "NOT_REAL"),
            "mean_prob_real_pct": round(sum(r["probability_real_pct"] for r in unblind_ok) / max(1, len(unblind_ok)), 4),
            "max_prob_real_pct": max((r["probability_real_pct"] for r in unblind_ok), default=None),
        },
        "blind": blind_res,
        "unblinded": unblind_res,
    }
    (RES / "frontier_jury_12.json").write_text(json.dumps(out, indent=2))
    print("\nSUMMARY:", json.dumps({"blind": out["blind_summary"], "unblinded": out["unblinded_summary"]}, indent=2))


if __name__ == "__main__":
    main()
