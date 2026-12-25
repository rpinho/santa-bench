Checks are done: I re-derived everything with my own code and compared the snapshot with NORAD's live server. Report below.

# Referee report: norad_santa_telemetry_1224

**1. Provenance: PASS, with a wording error**
- The snapshot SHA-256 matches. All 94 slice hashes and ephemeris arrays match the raw slices.
- I re-fetched `Santa.js`, `523jmq.js` and `qw3i1t.js` from route.noradsanta.org, and all three hashes match.
- The counts hold: 552 uniquely named surface stops + ISS (the missing packet id 295) = 553 waypoints and 553 contiguous hops.
- There are 26,803 unique ECEF samples (29,668 before removing slice overlaps). Takeoff is 11:00:00Z and landing 10:14:15Z.
- **This is a pre-computed script, not radar.** The snapshot was fetched at 00:52:30Z, yet 11,013 of 26,803 samples (41%) are timestamped later, up to 9.4 h ahead.

**2. Kinematics: hops PASS, peak acceleration FAIL**

| Hop | dt (s) | Miles | Avg mph | % c | Peak mph |
|---|---|---|---|---|---|
| Esso → Wake Island | 120 | 2,565.48 | 76,964.4 | 0.01148 | 152,988 |
| Estes Park → Moab | 30 | 248.18 | 29,781.2 | 0.00444 | 60,557 |
| Port-aux-Français → Antananarivo | 480 | 2,440.20 | 18,301.5 | 0.00273 | 30,037 |
| Monrovia → Freetown | 45 | 225.31 | 18,024.5 | 0.00269 | 33,391 |
| ISS → Monrovia | 105 | 500.89 | 17,173.3 | 0.00256 | 44,676 |

- Peak speed of 152,988 mph (0.0228% c) is confirmed, at Wake Island, 11:25:30Z, 33 km altitude.
- **681.0 G is not the peak.** `valid_dt = dt_ephem > 0.5` in script 01 discards 10,774 of 26,802 intervals, including the hardest manoeuvres. Of those, 266 exceed 681 G.
- With all intervals included, the peak is **31,582 G** over a 0.05 s step at Wake Island, 11:25:30Z. Averaged over a full second, the maximum is still about 4,143 G, near Moab.
- The ISS → Monrovia 17,173 mph is ground-track speed only. Including the descent, the 3D path averages about 20,393 mph, so card 1's "17,173 mph descent" is mislabelled.

**3. Stagnation temperature: arithmetic PASS, caveat needed**

| Speed | T0 at 288.15 K | T0 at 231 K | Multiple of 5,778 K |
|---|---|---|---|
| Fastest-hop average | 589,420 K (1,060,497 °F) | 589,363 K | 102.0× |
| Ephemeris peak | 2,328,097 K | 2,328,040 K | 402.9× |

- Altitude changes T0 by only 57 K (about 0.01%), because T0 ≈ T_inf + v²/(2cp). M must use the local sound speed.
- Constant gamma = 1.4 is not physical here. Dissociation, ionization and radiation would hold the real gas temperature far below these values. I did not compute a real-gas value.
- Card 1 attaches "ideal-gas bound" only to the 403× line. The "102x the Sun" headline needs it too.

**4. Gifts counter: PASS**
- Across all 94 slices, the only in-flight ramp is `[0, 0, 83655, 8283851939]`, which is 99,023.99 gifts/s. The other values are the constants before takeoff and after landing.
- `is_strictly_linear_2pt` only tests array length and leading zeros on the final slice. The conclusion is still right.

**5. TSP: numbers PASS, "optimal" FAIL**

| Tour | Miles | Saved |
|---|---|---|
| NORAD surface route | 238,714.8 | n/a |
| Unconstrained 2-opt | 189,865.2 | 48,849.6 (20.5%) |
| Same-hour 2-opt | 232,135.8 | 6,579.0 (2.8%) |

- Both tours are valid permutations of all 552 stops, closed at the North Pole. The same-hour tour keeps every stop in its original hour bucket.
- **2-opt is a local optimum, not the optimum.** Adding Or-opt moves gave me a valid tour of **184,752.4 mi (22.6% saved)**. Card 2's "2-opt Optimal" is therefore false, and the savings are lower bounds on what is achievable.
- The unconstrained tour ignores local night, so "wasted" is only a geometric statement.
- "102,271 miles flown backwards" counts the full length of 226 hops that drift more than 0.5° east, including mostly north-south ones such as Esso → Wake. The eastward component is only about 47,990 mi.

**Required fixes**
1. Remove the `dt > 0.5` filter, and replace 681 G with 31,582 G (0.05 s step) or a peak with a stated averaging window. Update the JSON and card 2.
2. Drop "optimal"; say "2-opt heuristic" and "at least" for the savings.
3. Replace "3D radar samples", "Radar Acceleration", "recorded" and "military-tracked" with "published/scripted ephemeris".
4. Reword the 102,271-mile claim as "total length of 226 hops with a net eastward shift".

**Recommended fixes**
1. Put the ideal-gas caveat on the 102× headline.
2. Relabel the ISS speed as ground-track.
3. Rename `tsp_westward_tz_*`, since that tour enforces hour buckets and not westward travel.

The data and most headline numbers reproduce. The peak-acceleration and optimality claims do not stand as written.

VERDICT: REVISE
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
