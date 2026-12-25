# SANTA-BENCH: Is Santa Claus Real?

A deterministic 57-clip computer-vision forensics audit, hypersonic flight-physics check, and 12-model blind frontier AI jury.

- **New (Dec 2026):** [2026 NORAD Santa Telemetry Audit (`norad_2026_telemetry/`)](norad_2026_telemetry/) - Aerospace physics, flat-clock gift counter (`99,024 gifts/sec`), and 2-opt route audit (`48,850` wasted miles) of NORAD's live 2026 CZML flight feed.

![Video Forensics (1 of 3)](figures/santa_x_card_1_clips.png)
![Flight Physics (2 of 3)](figures/santa_x_card_2_physics.png)
![Frontier AI Jury (3 of 3)](figures/santa_x_card_3_jury.png)

## Summary of Verified Findings (`N = 57` Clips)

1. **57-Clip Security Camera Audit (`results/santa_forensics_v3.json`):**
   - Harvested 82 unique YouTube Santa CCTV, Ring, Blink, Wyze, Arlo, Nest, and dashcam clips (deduplicated by video ID and SHA-256). Visual contact-sheet QC excluded 25 promos, commercials, and off-topic videos, leaving **57 verified Santa sighting clips**.
   - **44 / 57 (77.2%)** fail a near-monochrome infrared night-vision pixel test (`HSV saturation < 12.0` and `RGB channel spread < 2.0`).
   - **14 / 57 (24.6%)** contain verified hard splice cuts (adjacent-frame Pearson correlation `< 0.85`, mean grayscale jump `>= 15.0`, `> 10x` median diff, and manual review removing lighting/IR-mode switches).
   - **Hero Frozen-Clock Receipt (Clip 3):** A `176.3x` full-frame splice cut (`corr = -0.209`) at `f = 959` (`t = 31.97 s`) cuts from a CGI sky sleigh straight into a `CAM 03` fireplace shot whose on-screen timestamp (`24/12/2025 11:52:17 PM`) stays completely frozen for **528 consecutive frames (`17.60 seconds`)**.
   - **44 / 57 (77.2%)** show sustained standard human pose detections (`YOLOv8n-pose >= 5` sampled frames at `conf >= 0.35`, including `12 / 13` near-monochrome clips), while CGI flying sleighs trigger zero human poses inside the sleigh.

2. **Christmas Eve Flight Physics (31-Hour Time-Zone Window):**
   - **Primary scenario (800M homes, 0.5 miles / 0.8 km hop, 4.4 lbs gifts/home):** `7,169 stops/second` (`140 microseconds/home`), **`12.8 million mph` (`5,735 km/s`, `1.9%` the speed of light, `Mach 16,719`)**, `1.6 million metric tons` of gifts (`16 Nimitz aircraft carriers`), `2.63e22 J` kinetic energy (`~6.3M Mt TNT`), and `1.16e21 W` continuum drag extrapolation.
   - **Extreme lower bound (100M homes, 0.3 miles / 0.5 km hop):** still requires **`1.0 million mph`** (`448 km/s`, over `1,300x` the speed of sound).

3. **12-Model Blind vs. Unblinded Frontier Jury (`results/frontier_jury_12_v3.json`):**
   - Tested 12 frontier models across Anthropic, OpenAI, Google, xAI, Meta, Zhipu, and Moonshot via OpenRouter on an anonymized evidence dossier ("Entity X") and an unblinded control ("Santa Claus").
   - **Blind:** **12 / 12 `NOT REAL`** (`mean P = 0.0017%`, max `0.01%`).
   - **Unblinded:** **12 / 12 `NOT REAL`** (`mean P = 0.0102%`, max `0.10%`).

## Independent Blind Referee Verification
Audited across 3 rounds (`results/REFEREE_REPORT_V3_R3.md`, **`VERDICT: ACCEPT`**).

## Full Paper Plate
![Full 57-Clip Forensic Plate](figures/santa_forensics_plate_v3_2x.png)

## License & Disclosure
MIT License. Built with AI-assisted coding and analysis (Gemini, Claude, GPT) under human direction, visual QC, and independent blind referee verification.
