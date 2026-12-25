# 2026 NORAD Santa Telemetry Audit

An aerospace physics, gift-counter, and route-optimization audit of NORAD's live 2026 Santa Tracker CZML feed (`https://route.noradsanta.org/Santa.js`, 94 slices, 26,803 WGS84 ECEF ephemeris samples, 553 waypoints: 552 surface stops plus 1 orbital stop at the International Space Station).

![Speed Problem (Card 1 of 3)](cards/norad_eli5_card1.png)
![Gift Counter Audit (Card 2 of 3)](cards/norad_eli5_card2.png)
![Route Optimization (Card 3 of 3)](cards/norad_eli5_card3.png)

## Summary of Verified Findings

1. **Hypersonic Flight Physics (`results/norad_2026_audit.json`):**
   - **Fastest hop:** Esso, Russia to Wake Island (2,565 miles in 2 minutes flat) averages **`76,964 mph`** (`34.4 km/s`), with an ephemeris peak of **`152,988 mph`** (`68.4 km/s`).
   - **Ideal-gas stagnation heating:** At `76,964 mph`, ideal-gas stagnation temperature reaches ~`1,060,000 F` (~`102x` the surface of the Sun); at the `152,988 mph` ephemeris peak, it reaches ~`403x` the surface of the Sun (ideal-gas upper bound).
   - **G-load spikes:** Up to `31,582 G` over a raw `0.05 s` step at Wake Island (`4,158 G` over a 1-second window near Moab, Utah).

2. **Flat-Clock Gift Counter & Early Pre-Upload:**
   - NORAD's "live" gift counter is a strictly constant linear ramp from `0` to `8,283,851,939` over `83,655 s` (`23.24 hours`), ticking at **`99,024 gifts/sec`** regardless of whether Santa is over a major city, the empty Pacific Ocean, or the ISS.
   - **Pre-published telemetry:** `41%` of the flight schedule was already uploaded `9.4 hours` before landing (fetched at `2026-12-25T00:52:30Z`, while the final slice `523jmq.js` runs through `2026-12-25T10:14:15Z`).

3. **Route-Optimization (TSP) Audit:**
   - Across the 552 unique surface stops (closed tour starting and ending at the North Pole), NORAD's route covers **`238,715 miles`** (`384,174 km`), including **226 hops** with a net eastward shift (`102,271 miles` total; `47,990 miles` pure eastward zonal component).
   - A deterministic nearest-neighbor + 2-opt heuristic cuts the tour to `189,865 miles`, saving at least **`48,850 miles`** (`20.5%`, nearly 2 full laps around Earth). Even preserving NORAD's hourly time-zone windows, same-hour 2-opt saves at least `6,579 miles` (`2.8%`).

## Independent Blind Referee Verification

Audited by an independent blind referee (Opus 5.6) across two rounds:
- Round 1: [results/referee_opus.md](results/referee_opus.md)
- Round 2 follow-up: [results/referee_opus_v2.md](results/referee_opus_v2.md) (re-ran `scripts/01_norad_physics_audit.py` with byte-identical output to `results/norad_2026_audit.json`).

## Reproducibility

```bash
python3 scripts/01_norad_physics_audit.py
```

Requires `data/norad_2026_raw.json` (immutable snapshot of the 94 CZML slices from `https://route.noradsanta.org/Santa.js`).

## License & Disclosure

MIT License. Built with AI-assisted coding and analysis (Gemini, Claude, GPT) under human direction, visual QC, and independent blind referee verification.
