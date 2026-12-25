# Referee follow-up: norad_santa_telemetry_1224

Six of the seven fixes are clean. Fix 2 is only partly resolved, because the new wording puts a false statement on card 2.

I re-ran script 01, and its output is byte-identical to `results/norad_2026_audit.json`. I also read both cards; I couldn't re-render them (no matplotlib here), but their text matches script 02.

| Fix | Status | Check |
|---|---|---|
| Required 1: `dt > 0.5` filter | PASS | My own exact-time calculation gives 31,581.9 G over 0.05 s at Wake Island. The 1 s peak is 4,157.8 G near Moab, replacing my earlier estimate of about 4,143 G. |
| Required 2: "optimal" wording | **PARTIAL** | "Optimal" is gone and the savings correctly say "at least", but see below. |
| Required 3: radar / military | PASS | The only "radar" left is "Not Live Radar", which is correct. |
| Required 4: 102,271 mi | PASS | It now reads 226 hops, 102,271 mi total, 47,990 mi pure eastward. |
| Recommended 1: ideal-gas caveat | PASS | It is in the label and subtext of the 102x box. |
| Recommended 2: ISS speed | PASS | Card 1 says "ground track"; card 2 separates 501 mi ground from the 273 mi drop. |
| Recommended 3: rename | PASS | `tsp_same_hour_2opt_*` is used throughout, with no old keys left. |

**Remaining required fix**
- `scripts/02_render_cards.py:271` captions the distance bars "2-opt heuristic lower bounds". That is backwards: the *savings* are lower bounds, while the tour *lengths* are upper bounds on the shortest route. My 184,752 mi tour already beats the 189,865 mi shown.
- Change it to "NORAD's published route vs. 2-opt heuristic tours", then re-render card 2.

**Optional:** the summary print at `scripts/01_norad_physics_audit.py:656` has the same ambiguity; "savings are lower bounds" would fix it.

No numbers need to change. Once that caption is fixed and card 2 is re-rendered, I have no further objections and no new audit is needed.

VERDICT: REVISE
