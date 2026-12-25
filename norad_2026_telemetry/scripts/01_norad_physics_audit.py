#!/usr/bin/env python3
"""
Original Aerospace Physics & Route-Optimization Audit of NORAD's Live 2026 Santa Tracker.
Input:  data/norad_2026_raw.json (immutable snapshot from https://route.noradsanta.org/Santa.js)
Output: results/norad_2026_audit.json
"""
import datetime
import json
import math
import os
import numpy as np

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_PATH = os.path.join(BASE_DIR, "data/norad_2026_raw.json")
GOOGLE_PATH = os.path.join(BASE_DIR, "data/google_santa_2026_raw.json")
OUT_PATH = os.path.join(BASE_DIR, "results/norad_2026_audit.json")

# Physical constants (exact SI / WGS84 / IAU)
WGS84_A = 6378137.0               # m
WGS84_F = 1.0 / 298.257223563
WGS84_E2 = 2.0 * WGS84_F - WGS84_F ** 2
R_EARTH_MEAN_KM = 6371.0088       # IUGG mean Earth radius (km)
KM_PER_MILE = 1.609344            # exact international mile
C_LIGHT_MPS = 299792458.0         # exact m/s
G0_MPS2 = 9.80665                 # exact standard gravity m/s^2
T_AMB_SL_K = 288.15               # ISA sea-level standard temperature (K)
A_SOUND_SL_MPS = 340.294          # ISA sea-level speed of sound (m/s)
GAMMA_AIR = 1.4                   # diatomic ideal gas heat capacity ratio
T_SUN_SURFACE_K = 5778.0          # effective photospheric temperature of the Sun (K)


def parse_iso_utc(ts: str) -> float:
    """Parse ISO-8601 UTC timestamp string to Unix epoch seconds (float)."""
    ts = ts.strip()
    if ts.endswith("Z"):
        ts = ts[:-1] + "+00:00"
    # Handle fractional seconds longer than 6 digits (CZML has nanosecond/picosecond precision)
    if "." in ts:
        head, tail = ts.split(".", 1)
        if "+" in tail:
            frac, tz = tail.split("+", 1)
            frac = (frac + "000000")[:6]
            ts = f"{head}.{frac}+{tz}"
        else:
            frac = (tail + "000000")[:6]
            ts = f"{head}.{frac}"
    return datetime.datetime.fromisoformat(ts).timestamp()


def ecef_to_geodetic(x: float, y: float, z: float):
    """Exact iterative WGS84 ECEF (m) -> (lat_deg, lon_deg, alt_m)."""
    lon = math.atan2(y, x)
    p = math.hypot(x, y)
    if p < 1e-9:
        lat = math.copysign(math.pi / 2.0, z)
        b = WGS84_A * (1.0 - WGS84_F)
        alt = abs(z) - b
        return math.degrees(lat), math.degrees(lon), alt
    lat = math.atan2(z, p * (1.0 - WGS84_E2))
    for _ in range(12):
        sin_lat = math.sin(lat)
        N = WGS84_A / math.sqrt(1.0 - WGS84_E2 * sin_lat * sin_lat)
        alt = p / math.cos(lat) - N
        lat_new = math.atan2(z, p * (1.0 - WGS84_E2 * N / (N + alt)))
        if abs(lat_new - lat) < 1e-13:
            lat = lat_new
            break
        lat = lat_new
    sin_lat = math.sin(lat)
    N = WGS84_A / math.sqrt(1.0 - WGS84_E2 * sin_lat * sin_lat)
    alt = p / math.cos(lat) - N
    return math.degrees(lat), math.degrees(lon), alt


def haversine_km(lat1, lon1, lat2, lon2):
    """Great-circle surface distance in km (mean Earth radius 6371.0088 km)."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2.0) ** 2
    return 2.0 * R_EARTH_MEAN_KM * math.asin(min(1.0, math.sqrt(a)))


def haversine_matrix_km(lats, lons):
    """Vectorized NxN great-circle distance matrix in km."""
    phi = np.radians(lats)
    lam = np.radians(lons)
    dphi = phi[:, None] - phi[None, :]
    dlam = lam[:, None] - lam[None, :]
    a = np.sin(dphi / 2.0) ** 2 + np.cos(phi[:, None]) * np.cos(phi[None, :]) * np.sin(dlam / 2.0) ** 2
    return 2.0 * R_EARTH_MEAN_KM * np.arcsin(np.minimum(1.0, np.sqrt(a)))


def tour_length_km(order, dist_mat, closed=True):
    total = 0.0
    n = len(order)
    for i in range(n - 1):
        total += dist_mat[order[i], order[i + 1]]
    if closed and n > 1:
        total += dist_mat[order[-1], order[0]]
    return float(total)


def two_opt_closed(order, dist_mat, max_passes=200):
    """Deterministic 2-opt local search on a closed tour (keeps index 0 fixed at start/end)."""
    best = list(order)
    n = len(best)
    for _ in range(max_passes):
        improved = False
        for i in range(1, n - 1):
            a, b = best[i - 1], best[i]
            d_ab = dist_mat[a, b]
            for j in range(i + 1, n):
                c = best[j]
                d = best[0] if j == n - 1 else best[j + 1]
                delta = (dist_mat[a, c] + dist_mat[b, d]) - (d_ab + dist_mat[c, d])
                if delta < -1e-9:
                    best[i : j + 1] = reversed(best[i : j + 1])
                    d_ab = dist_mat[a, best[i]]
                    improved = True
        if not improved:
            break
    return best, tour_length_km(best, dist_mat, closed=True)


def nearest_neighbor_tour(dist_mat, start=0):
    n = dist_mat.shape[0]
    visited = np.zeros(n, dtype=bool)
    order = [start]
    visited[start] = True
    cur = start
    for _ in range(n - 1):
        dists = np.where(visited, np.inf, dist_mat[cur])
        nxt = int(np.argmin(dists))
        order.append(nxt)
        visited[nxt] = True
        cur = nxt
    return order


def two_opt_open_fixed_ends(order, dist_mat, max_passes=100):
    """2-opt on an open path with fixed start and end nodes."""
    best = list(order)
    n = len(best)
    if n <= 3:
        return best
    for _ in range(max_passes):
        improved = False
        for i in range(1, n - 2):
            a, b = best[i - 1], best[i]
            d_ab = dist_mat[a, b]
            for j in range(i + 1, n - 1):
                c, d = best[j], best[j + 1]
                delta = (dist_mat[a, c] + dist_mat[b, d]) - (d_ab + dist_mat[c, d])
                if delta < -1e-9:
                    best[i : j + 1] = reversed(best[i : j + 1])
                    d_ab = dist_mat[a, best[i]]
                    improved = True
        if not improved:
            break
    return best


def stagnation_temp(v_mps, t_amb_k=T_AMB_SL_K, a_sound_mps=A_SOUND_SL_MPS):
    """Ideal-gas aerodynamic stagnation temperature T0 = T_inf * (1 + (gamma-1)/2 * M^2)."""
    mach = v_mps / a_sound_mps
    t0_k = t_amb_k * (1.0 + 0.5 * (GAMMA_AIR - 1.0) * mach * mach)
    t0_f = (t0_k - 273.15) * 9.0 / 5.0 + 32.0
    sun_ratio = t0_k / T_SUN_SURFACE_K
    return {
        "speed_mps": v_mps,
        "speed_mph": v_mps * 3600.0 / (KM_PER_MILE * 1000.0),
        "mach_internal_only": mach,
        "T0_K": t0_k,
        "T0_F": t0_f,
        "sun_surface_multiple": sun_ratio,
    }


def main():
    raw = json.load(open(RAW_PATH))
    pkts = raw["final_czml_packets"]

    # 1. Stitch Santa ECEF ephemeris across all 94 slices
    ephem_map = {}
    for blk in raw["ephemeris_blocks"]:
        epoch_s = parse_iso_utc(blk["epoch"])
        arr = blk["cartesianVelocity"]
        for k in range(0, len(arr), 7):
            t_s = epoch_s + arr[k]
            t_key = round(t_s, 3)
            if t_key not in ephem_map:
                ephem_map[t_key] = (t_s, arr[k + 1], arr[k + 2], arr[k + 3], arr[k + 4], arr[k + 5], arr[k + 6])

    ephem = [ephem_map[k] for k in sorted(ephem_map.keys())]
    ephem_t = np.array([e[0] for e in ephem])
    ephem_pos = np.array([[e[1], e[2], e[3]] for e in ephem])
    ephem_vel = np.array([[e[4], e[5], e[6]] for e in ephem])
    ephem_speed = np.linalg.norm(ephem_vel, axis=1)

    # Geodetic altitude at every ephemeris sample
    ephem_alts = np.array([ecef_to_geodetic(p[0], p[1], p[2])[2] for p in ephem_pos])

    # Instantaneous acceleration between ALL consecutive ephemeris samples (no arbitrary dt > 0.5 filter!)
    dt_ephem = np.diff(ephem_t)
    dv_ephem = np.diff(ephem_vel, axis=0)
    valid_dt = dt_ephem > 1e-6
    acc_vec = np.zeros_like(dv_ephem)
    acc_vec[valid_dt] = dv_ephem[valid_dt] / dt_ephem[valid_dt, None]
    acc_mag = np.linalg.norm(acc_vec, axis=1)
    acc_g = acc_mag / G0_MPS2

    # Also compute peak acceleration averaged over a >= 1.0 s window (dv / dt for earliest j with t[j]-t[i] >= 1.0)
    best_1s_g = 0.0
    best_1s_idx = 0
    best_1s_dt = 0.0
    j_ptr = 0
    n_ep = len(ephem_t)
    for i in range(n_ep):
        while j_ptr < n_ep and (ephem_t[j_ptr] - ephem_t[i]) < 1.0 - 1e-9:
            j_ptr += 1
        if j_ptr >= n_ep:
            break
        dt_w = ephem_t[j_ptr] - ephem_t[i]
        if dt_w <= 2.5:  # genuine ~1s window
            g_w = float(np.linalg.norm(ephem_vel[j_ptr] - ephem_vel[i]) / dt_w / G0_MPS2)
            if g_w > best_1s_g:
                best_1s_g = g_w
                best_1s_idx = i
                best_1s_dt = float(dt_w)

    # Peak ephemeris speed & acceleration
    idx_vmax = int(np.argmax(ephem_speed))
    v_ephem_max_mps = float(ephem_speed[idx_vmax])
    t_vmax_iso = datetime.datetime.fromtimestamp(ephem_t[idx_vmax], tz=datetime.timezone.utc).isoformat()
    lat_vmax, lon_vmax, alt_vmax = ecef_to_geodetic(*ephem_pos[idx_vmax])

    idx_amax = int(np.argmax(acc_g))
    a_ephem_max_g = float(acc_g[idx_amax])
    a_ephem_max_dt_s = float(dt_ephem[idx_amax])
    t_amax_iso = datetime.datetime.fromtimestamp(ephem_t[idx_amax], tz=datetime.timezone.utc).isoformat()
    lat_amax, lon_amax, alt_amax = ecef_to_geodetic(*ephem_pos[idx_amax])
    t_a1s_iso = datetime.datetime.fromtimestamp(ephem_t[best_1s_idx], tz=datetime.timezone.utc).isoformat()
    lat_a1s, lon_a1s, alt_a1s = ecef_to_geodetic(*ephem_pos[best_1s_idx])

    # 2. Build complete chronological stop list from route_transitions + packet positions
    pkt_by_name = {}
    for p in pkts:
        if p.get("id") not in ("document", "Santa", "route"):
            pkt_by_name[p["name"]] = p

    seen_trans = set()
    transitions = []
    for blk in raw["route_transitions"]:
        prevs = blk["previous"]
        nexts = blk["next"]
        for p_item, n_item in zip(prevs, nexts):
            key = (p_item["interval"], p_item["string"], n_item["string"])
            if key not in seen_trans:
                seen_trans.add(key)
                t0_str, t1_str = p_item["interval"].split("/")
                transitions.append({
                    "t_start_iso": t0_str,
                    "t_end_iso": t1_str,
                    "t_start_s": parse_iso_utc(t0_str),
                    "t_end_s": parse_iso_utc(t1_str),
                    "from_name": p_item["string"],
                    "to_name": n_item["string"],
                })
    transitions.sort(key=lambda x: x["t_start_s"])

    # Resolve coordinates for every stop in transitions
    def get_stop_coords(name, t_s):
        if name in pkt_by_name:
            p = pkt_by_name[name]
            xyz = p["position"]["cartesian"]
            lat, lon, alt = ecef_to_geodetic(*xyz)
            img = p.get("billboard", {}).get("image", "")
            return {
                "name": name,
                "packet_id": int(p["id"]),
                "kind": "north_pole" if img == "npole.png" else ("santa_cam" if img == "play.png" else "gift_stop"),
                "ecef_m": xyz,
                "lat": lat,
                "lon": lon,
                "alt_m": alt,
            }
        # International Space Station (Stop 295): get Santa's exact ephemeris position at arrival t_s
        idx = int(np.argmin(np.abs(ephem_t - t_s)))
        xyz = ephem_pos[idx].tolist()
        lat, lon, alt = ecef_to_geodetic(*xyz)
        return {
            "name": name,
            "packet_id": 295,
            "kind": "orbital_iss",
            "ecef_m": xyz,
            "lat": lat,
            "lon": lon,
            "alt_m": alt,
            "ephem_dt_offset_s": float(ephem_t[idx] - t_s),
        }

    stops = []
    for idx, tr in enumerate(transitions):
        st = get_stop_coords(tr["from_name"], tr["t_start_s"])
        st["stop_index"] = idx
        st["arrival_utc"] = tr["t_start_iso"]
        st["arrival_s"] = tr["t_start_s"]
        stops.append(st)
    # Final return to North Pole
    last_tr = transitions[-1]
    end_stop = get_stop_coords(last_tr["to_name"], last_tr["t_end_s"])
    end_stop["stop_index"] = len(stops)
    end_stop["arrival_utc"] = last_tr["t_end_iso"]
    end_stop["arrival_s"] = last_tr["t_end_s"]
    stops.append(end_stop)

    # 3. Compute Hop-by-Hop Kinematics (553 hops)
    hops = []
    for i in range(len(stops) - 1):
        s0 = stops[i]
        s1 = stops[i + 1]
        dt_s = s1["arrival_s"] - s0["arrival_s"]
        dist_km = haversine_km(s0["lat"], s0["lon"], s1["lat"], s1["lon"])
        dist_miles = dist_km / KM_PER_MILE
        v_mps = (dist_km * 1000.0) / dt_s if dt_s > 0 else 0.0
        v_mph = dist_miles / (dt_s / 3600.0) if dt_s > 0 else 0.0
        v_pct_c = 100.0 * v_mps / C_LIGHT_MPS
        # Also compute 3D Euclidean chord and peak ephemeris speed inside this hop window
        mask = (ephem_t >= s0["arrival_s"]) & (ephem_t <= s1["arrival_s"])
        hop_ephem_vmax_mps = float(np.max(ephem_speed[mask])) if np.any(mask) else None
        hop_ephem_altmax_km = float(np.max(ephem_alts[mask]) / 1000.0) if np.any(mask) else None
        hops.append({
            "hop_index": i,
            "from": s0["name"],
            "to": s1["name"],
            "from_kind": s0["kind"],
            "to_kind": s1["kind"],
            "from_lat": round(s0["lat"], 5),
            "from_lon": round(s0["lon"], 5),
            "to_lat": round(s1["lat"], 5),
            "to_lon": round(s1["lon"], 5),
            "t_start_utc": s0["arrival_utc"],
            "t_end_utc": s1["arrival_utc"],
            "dt_s": dt_s,
            "dist_km": dist_km,
            "dist_miles": dist_miles,
            "avg_speed_mps": v_mps,
            "avg_speed_mph": v_mph,
            "avg_speed_pct_c": v_pct_c,
            "ephem_peak_speed_mps": hop_ephem_vmax_mps,
            "ephem_peak_speed_mph": (hop_ephem_vmax_mps * 3600.0 / (KM_PER_MILE * 1000.0)) if hop_ephem_vmax_mps else None,
            "ephem_max_alt_km": hop_ephem_altmax_km,
        })

    total_dist_km = sum(h["dist_km"] for h in hops)
    total_dist_miles = total_dist_km / KM_PER_MILE
    total_flight_s = stops[-1]["arrival_s"] - stops[0]["arrival_s"]
    mean_speed_mph = total_dist_miles / (total_flight_s / 3600.0)
    mean_speed_mps = (total_dist_km * 1000.0) / total_flight_s

    hops_by_speed = sorted(hops, key=lambda h: h["avg_speed_mph"], reverse=True)
    fastest_hop = hops_by_speed[0]
    # Also check fastest ground-to-ground hop (excluding ISS & DSP satellite if applicable)
    ground_hops = [h for h in hops if h["from_kind"] != "orbital_iss" and h["to_kind"] != "orbital_iss"
                   and "DSP Satellite" not in h["from"] and "DSP Satellite" not in h["to"]]
    fastest_ground_hop = max(ground_hops, key=lambda h: h["avg_speed_mph"])

    # Compute turn G-forces at stops (change in velocity vector between consecutive hops)
    # Using great-circle initial/final unit tangent vectors on sphere
    def unit_vec(lat, lon):
        phi, lam = math.radians(lat), math.radians(lon)
        return np.array([math.cos(phi) * math.cos(lam), math.cos(phi) * math.sin(lam), math.sin(phi)])

    turn_events = []
    for i in range(1, len(hops)):
        h_in = hops[i - 1]
        h_out = hops[i]
        # Heading change at stop i
        p_prev = unit_vec(h_in["from_lat"], h_in["from_lon"])
        p_cur = unit_vec(h_in["to_lat"], h_in["to_lon"])
        p_next = unit_vec(h_out["to_lat"], h_out["to_lon"])
        # Tangent incoming direction at p_cur: project (p_cur - p_prev) onto tangent plane
        t_in = p_cur - p_prev
        t_in = t_in - np.dot(t_in, p_cur) * p_cur
        t_out = p_next - p_cur
        t_out = t_out - np.dot(t_out, p_cur) * p_cur
        n_in, n_out = np.linalg.norm(t_in), np.linalg.norm(t_out)
        if n_in > 1e-12 and n_out > 1e-12:
            t_in /= n_in
            t_out /= n_out
            cos_th = float(np.clip(np.dot(t_in, t_out), -1.0, 1.0))
            turn_deg = math.degrees(math.acos(cos_th))
            # Instantaneous delta-v required at the stop to redirect from v_in to v_out
            v_in_vec = h_in["avg_speed_mps"] * t_in
            v_out_vec = h_out["avg_speed_mps"] * t_out
            dv_mps = float(np.linalg.norm(v_out_vec - v_in_vec))
            # If executed over 1 second vs over 10 seconds
            turn_events.append({
                "stop": stops[i]["name"],
                "turn_angle_deg": turn_deg,
                "v_in_mph": h_in["avg_speed_mph"],
                "v_out_mph": h_out["avg_speed_mph"],
                "delta_v_mps": dv_mps,
                "g_if_1s_turn": dv_mps / G0_MPS2,
                "g_if_10s_turn": (dv_mps / 10.0) / G0_MPS2,
            })
    turn_events.sort(key=lambda x: x["delta_v_mps"], reverse=True)

    # 4. Aerodynamic Stagnation Temperature
    heating_fastest_hop = stagnation_temp(fastest_hop["avg_speed_mps"])
    heating_fastest_ground = stagnation_temp(fastest_ground_hop["avg_speed_mps"])
    heating_ephem_peak = stagnation_temp(v_ephem_max_mps)

    # 5. Gift-Delivery Rate & Anomaly Audit (NORAD vs Google cross-check)
    route_pkt = next(p for p in pkts if p.get("id") == "route")
    presents_czml = route_pkt["presents"]
    ramp = presents_czml[0]["number"]
    norad_total_gifts = ramp[3]
    norad_ramp_s = ramp[2]
    norad_gifts_per_sec = norad_total_gifts / norad_ramp_s
    # Verify if NORAD's presents counter is strictly a 2-point linear ramp across the entire mission
    is_strictly_linear_2pt = (len(ramp) == 4 and ramp[0] == 0 and ramp[1] == 0)

    # Cross-check Google Santa Tracker's per-stop presentsDelivered
    google_audit = None
    if os.path.exists(GOOGLE_PATH):
        gdata = json.load(open(GOOGLE_PATH))
        gdest = gdata.get("destinations", [])
        g_rates = []
        for i in range(1, len(gdest)):
            dp = gdest[i].get("presentsDelivered", 0) - gdest[i - 1].get("presentsDelivered", 0)
            dt_g = (gdest[i]["departure"] - gdest[i]["arrival"]) / 1000.0
            dt_step = (gdest[i]["arrival"] - gdest[i - 1]["arrival"]) / 1000.0
            if dt_step > 0 and dp > 0:
                g_rates.append({
                    "city": f"{gdest[i].get('city')}, {gdest[i].get('region')}",
                    "delta_presents": dp,
                    "dt_step_s": dt_step,
                    "gifts_per_sec_over_step": dp / dt_step,
                })
        g_rates.sort(key=lambda x: x["gifts_per_sec_over_step"], reverse=True)
        google_audit = {
            "total_stops": len(gdest),
            "final_presents": gdest[-1].get("presentsDelivered", 0) if gdest else 0,
            "peak_stop_burst": g_rates[0] if g_rates else None,
        }

    # 6. Traveling Salesman Problem (TSP) Optimality Audit on NORAD's exact surface stops
    # Exclude only the orbital ISS stop (#295) so all 552 unique surface stops (starting & ending at North Pole, index 0) are on Earth's surface
    surface_stops = [s for s in stops[:-1] if s["kind"] != "orbital_iss"]
    n_surf = len(surface_stops)
    surf_lats = np.array([s["lat"] for s in surface_stops])
    surf_lons = np.array([s["lon"] for s in surface_stops])
    dist_mat = haversine_matrix_km(surf_lats, surf_lons)

    norad_surface_order = list(range(n_surf))
    norad_surface_km = tour_length_km(norad_surface_order, dist_mat, closed=True)
    norad_surface_miles = norad_surface_km / KM_PER_MILE

    # Mode A: Unconstrained 2-opt TSP (take best of: 2-opt from NORAD order, and 2-opt from Nearest Neighbor)
    opt_from_norad, km_from_norad = two_opt_closed(norad_surface_order, dist_mat)
    nn_order = nearest_neighbor_tour(dist_mat, start=0)
    opt_from_nn, km_from_nn = two_opt_closed(nn_order, dist_mat)
    if km_from_nn < km_from_norad:
        tsp_unconstrained_order, tsp_unconstrained_km = opt_from_nn, km_from_nn
        tsp_unconstrained_init = "nearest_neighbor+2opt"
    else:
        tsp_unconstrained_order, tsp_unconstrained_km = opt_from_norad, km_from_norad
        tsp_unconstrained_init = "norad+2opt"
    tsp_unconstrained_miles = tsp_unconstrained_km / KM_PER_MILE

    # Mode B: Same-Hour Time-Zone-Preserving 2-opt TSP
    # Keep every stop in the EXACT UTC hour NORAD visited it (100% preserving midnight Christmas Eve timing!),
    # and run deterministic 2-opt within each hour (fixing only the North Pole start/end).
    t0_mission = surface_stops[0]["arrival_s"]
    hour_buckets = {}
    for idx in range(1, n_surf):
        hr = int((surface_stops[idx]["arrival_s"] - t0_mission) // 3600)
        hour_buckets.setdefault(hr, []).append(idx)

    tz_order = [0]
    for hr in sorted(hour_buckets.keys()):
        b_nodes = hour_buckets[hr]
        # Start from NORAD's own ordering within this hour, also try nearest-neighbor, keep shorter
        prev_anchor = tz_order[-1]
        # Candidate 1: NORAD order within hour + 2-opt
        cand1 = [prev_anchor] + list(b_nodes)
        # Candidate 2: NN within hour + 2-opt
        rem = set(b_nodes)
        cand2 = [prev_anchor]
        cur = prev_anchor
        while rem:
            nxt = min(rem, key=lambda u: dist_mat[cur, u])
            cand2.append(nxt)
            rem.remove(nxt)
            cur = nxt

        def opt_open_fixed_start(path):
            p = list(path)
            m = len(p)
            for _ in range(100):
                improved = False
                for i in range(1, m - 1):
                    for j in range(i + 1, m):
                        a, b_node = p[i - 1], p[i]
                        c = p[j]
                        if j + 1 < m:
                            d_node = p[j + 1]
                            delta = (dist_mat[a, c] + dist_mat[b_node, d_node]) - (dist_mat[a, b_node] + dist_mat[c, d_node])
                        else:
                            delta = dist_mat[a, c] - dist_mat[a, b_node]
                        if delta < -1e-9:
                            p[i : j + 1] = reversed(p[i : j + 1])
                            improved = True
                if not improved:
                    break
            length = sum(dist_mat[p[k], p[k + 1]] for k in range(m - 1))
            return p, length

        p1, l1 = opt_open_fixed_start(cand1)
        p2, l2 = opt_open_fixed_start(cand2)
        best_sub = p1[1:] if l1 <= l2 else p2[1:]
        tz_order.extend(best_sub)

    tsp_tz_km = tour_length_km(tz_order, dist_mat, closed=True)
    tsp_tz_miles = tsp_tz_km / KM_PER_MILE

    # Compute hops with net eastward shift (>0.5 deg east) AND pure eastward zonal component
    eastward_hops = []
    eastward_zonal_km = 0.0
    for h in hops:
        dlon = h["to_lon"] - h["from_lon"]
        if dlon > 180.0:
            dlon -= 360.0
        elif dlon < -180.0:
            dlon += 360.0
        if dlon > 0.5 and h["from_kind"] != "north_pole" and h["to_kind"] != "north_pole":
            eastward_hops.append((dlon, h))
            mid_lat_rad = math.radians(0.5 * (h["from_lat"] + h["to_lat"]))
            eastward_zonal_km += R_EARTH_MEAN_KM * math.radians(dlon) * math.cos(mid_lat_rad)
    eastward_backtrack_km = sum(h["dist_km"] for _, h in eastward_hops)
    eastward_backtrack_miles = eastward_backtrack_km / KM_PER_MILE
    eastward_zonal_miles = eastward_zonal_km / KM_PER_MILE

    audit = {
        "metadata": raw["metadata"],
        "mission_summary": {
            "takeoff_utc": stops[0]["arrival_utc"],
            "landing_utc": stops[-1]["arrival_utc"],
            "total_flight_seconds": total_flight_s,
            "total_flight_hours": total_flight_s / 3600.0,
            "unique_waypoints": len(stops) - 1,
            "surface_stops": n_surf,
            "orbital_stops": 1,
            "total_hops": len(hops),
            "total_great_circle_km": total_dist_km,
            "total_great_circle_miles": total_dist_miles,
            "earth_circumferences": total_dist_km / 40075.017,
            "mean_speed_mph": mean_speed_mph,
            "mean_speed_mps": mean_speed_mps,
            "mean_speed_pct_c": 100.0 * mean_speed_mps / C_LIGHT_MPS,
            "ephemeris_samples_count": len(ephem),
            "ephemeris_max_altitude_km": float(np.max(ephem_alts) / 1000.0),
            "ephemeris_median_altitude_km": float(np.median(ephem_alts) / 1000.0),
        },
        "fastest_hop_overall": fastest_hop,
        "fastest_ground_hop": fastest_ground_hop,
        "top_10_fastest_hops": hops_by_speed[:10],
        "ephemeris_peaks": {
            "peak_3d_speed_mps": v_ephem_max_mps,
            "peak_3d_speed_mph": v_ephem_max_mps * 3600.0 / (KM_PER_MILE * 1000.0),
            "peak_3d_speed_pct_c": 100.0 * v_ephem_max_mps / C_LIGHT_MPS,
            "peak_3d_speed_utc": t_vmax_iso,
            "peak_3d_speed_lat_lon_alt_km": [round(lat_vmax, 4), round(lon_vmax, 4), round(alt_vmax / 1000.0, 2)],
            "peak_ephem_accel_raw_step_g": a_ephem_max_g,
            "peak_ephem_accel_raw_step_dt_s": round(a_ephem_max_dt_s, 4),
            "peak_ephem_accel_raw_step_utc": t_amax_iso,
            "peak_ephem_accel_raw_step_lat_lon_alt_km": [round(lat_amax, 4), round(lon_amax, 4), round(alt_amax / 1000.0, 2)],
            "peak_ephem_accel_1s_window_g": best_1s_g,
            "peak_ephem_accel_1s_window_dt_s": round(best_1s_dt, 4),
            "peak_ephem_accel_1s_window_utc": t_a1s_iso,
            "peak_ephem_accel_1s_window_lat_lon_alt_km": [round(lat_a1s, 4), round(lon_a1s, 4), round(alt_a1s / 1000.0, 2)],
        },
        "top_5_turn_events": turn_events[:5],
        "aerodynamic_stagnation_heating": {
            "formula": "T0 = T_inf * (1 + ((gamma - 1)/2) * M^2), ISA sea-level T_inf=288.15 K, a=340.294 m/s, gamma=1.4, Sun surface=5778 K (ideal-gas upper bound)",
            "at_fastest_hop_avg_speed": heating_fastest_hop,
            "at_fastest_ground_hop_avg_speed": heating_fastest_ground,
            "at_ephemeris_peak_speed": heating_ephem_peak,
        },
        "gifts_audit": {
            "norad_total_gifts": norad_total_gifts,
            "norad_ramp_seconds": norad_ramp_s,
            "norad_gifts_per_second": norad_gifts_per_sec,
            "norad_is_strictly_constant_linear_clock": is_strictly_linear_2pt,
            "norad_raw_presents_czml": presents_czml,
            "google_santa_tracker_crosscheck": google_audit,
        },
        "tsp_audit": {
            "stop_set": "552 unique surface stops (excluding orbital ISS stop #295), closed tour starting and ending at North Pole, Arctic",
            "note": "2-opt is a deterministic local-search heuristic; savings below are strict lower bounds on achievable geometric savings.",
            "norad_surface_tour_km": norad_surface_km,
            "norad_surface_tour_miles": norad_surface_miles,
            "tsp_unconstrained_method": tsp_unconstrained_init,
            "tsp_unconstrained_km": tsp_unconstrained_km,
            "tsp_unconstrained_miles": tsp_unconstrained_miles,
            "saved_vs_unconstrained_lower_bound_km": norad_surface_km - tsp_unconstrained_km,
            "saved_vs_unconstrained_lower_bound_miles": norad_surface_miles - tsp_unconstrained_miles,
            "saved_vs_unconstrained_lower_bound_pct": 100.0 * (norad_surface_km - tsp_unconstrained_km) / norad_surface_km,
            "tsp_same_hour_2opt_km": tsp_tz_km,
            "tsp_same_hour_2opt_miles": tsp_tz_miles,
            "saved_vs_same_hour_lower_bound_km": norad_surface_km - tsp_tz_km,
            "saved_vs_same_hour_lower_bound_miles": norad_surface_miles - tsp_tz_miles,
            "saved_vs_same_hour_lower_bound_pct": 100.0 * (norad_surface_km - tsp_tz_km) / norad_surface_km,
            "net_eastward_shift_hops_count": len(eastward_hops),
            "net_eastward_shift_hops_total_miles": eastward_backtrack_miles,
            "net_eastward_zonal_component_miles": eastward_zonal_miles,
        },
        "route_coords_for_plotting": {
            "norad_surface_lat_lon": [[round(s["lat"], 4), round(s["lon"], 4)] for s in surface_stops],
            "tsp_unconstrained_order": tsp_unconstrained_order,
            "tsp_same_hour_2opt_order": tz_order,
        },
    }

    with open(OUT_PATH, "w") as f:
        json.dump(audit, f, indent=2)

    # Print crisp executive summary
    print("=== NORAD 2026 LIVE TELEMETRY AUDIT SUMMARY ===")
    ms = audit["mission_summary"]
    print(f"Mission: {ms['takeoff_utc']} -> {ms['landing_utc']} ({ms['total_flight_hours']:.3f} h, {ms['total_flight_seconds']:.0f} s)")
    print(f"Waypoints: {ms['unique_waypoints']} ({ms['surface_stops']} surface + {ms['orbital_stops']} orbital ISS), {ms['total_hops']} hops")
    print(f"Total Great-Circle Distance: {ms['total_great_circle_miles']:,.1f} miles ({ms['total_great_circle_km']:,.1f} km = {ms['earth_circumferences']:.2f}x around Earth)")
    print(f"Mean Speed: {ms['mean_speed_mph']:,.0f} mph ({ms['mean_speed_pct_c']:.5f}% c)")
    print(f"Ephemeris: {ms['ephemeris_samples_count']:,} 3D samples, median alt {ms['ephemeris_median_altitude_km']:.1f} km, max alt {ms['ephemeris_max_altitude_km']:.1f} km")
    fh = audit["fastest_hop_overall"]
    print(f"\nFastest Hop Overall: {fh['from']} -> {fh['to']}")
    print(f"  {fh['dist_miles']:,.1f} mi in {fh['dt_s']:.1f} s = {fh['avg_speed_mph']:,.0f} mph ({fh['avg_speed_pct_c']:.4f}% c)")
    fgh = audit["fastest_ground_hop"]
    print(f"Fastest Ground-to-Ground Hop: {fgh['from']} -> {fgh['to']}")
    print(f"  {fgh['dist_miles']:,.1f} mi in {fgh['dt_s']:.1f} s = {fgh['avg_speed_mph']:,.0f} mph ({fgh['avg_speed_pct_c']:.4f}% c)")
    ep = audit["ephemeris_peaks"]
    print(f"\nPeak 3D Ephemeris Speed: {ep['peak_3d_speed_mph']:,.0f} mph ({ep['peak_3d_speed_pct_c']:.4f}% c) at {ep['peak_3d_speed_utc']} (alt {ep['peak_3d_speed_lat_lon_alt_km'][2]} km)")
    print(f"Peak Ephemeris Acceleration (raw {ep['peak_ephem_accel_raw_step_dt_s']}s step): {ep['peak_ephem_accel_raw_step_g']:,.1f} G at {ep['peak_ephem_accel_raw_step_utc']}")
    print(f"Peak Ephemeris Acceleration (1s window): {ep['peak_ephem_accel_1s_window_g']:,.1f} G at {ep['peak_ephem_accel_1s_window_utc']}")
    print(f"Peak Turn Event (1s / 10s): {turn_events[0]['stop']} ({turn_events[0]['turn_angle_deg']:.1f} deg, {turn_events[0]['g_if_1s_turn']:,.0f} G / {turn_events[0]['g_if_10s_turn']:,.0f} G)")
    ht = audit["aerodynamic_stagnation_heating"]["at_fastest_hop_avg_speed"]
    ht_ep = audit["aerodynamic_stagnation_heating"]["at_ephemeris_peak_speed"]
    print(f"\nStagnation Heating (Fastest Hop, ideal-gas): {ht['T0_F']:,.0f} F ({ht['T0_K']:,.0f} K = {ht['sun_surface_multiple']:.1f}x Surface of the Sun)")
    print(f"Stagnation Heating (Ephemeris Peak, ideal-gas): {ht_ep['T0_F']:,.0f} F ({ht_ep['T0_K']:,.0f} K = {ht_ep['sun_surface_multiple']:.1f}x Surface of the Sun)")
    ga = audit["gifts_audit"]
    print(f"\nGifts Delivered: {ga['norad_total_gifts']:,} over {ga['norad_ramp_seconds']:,} s = {ga['norad_gifts_per_second']:,.1f} gifts/sec (strictly constant 2-pt linear clock={ga['norad_is_strictly_constant_linear_clock']})")
    tsp = audit["tsp_audit"]
    print(f"\nTSP Audit (552 surface stops, closed tour; 2-opt savings are lower bounds):")
    print(f"  NORAD Actual Surface Route:  {tsp['norad_surface_tour_miles']:,.1f} miles ({tsp['norad_surface_tour_km']:,.1f} km)")
    print(f"  Same-Hour 2-opt Heuristic:   {tsp['tsp_same_hour_2opt_miles']:,.1f} miles -> saves at least {tsp['saved_vs_same_hour_lower_bound_miles']:,.1f} miles ({tsp['saved_vs_same_hour_lower_bound_pct']:.1f}%)")
    print(f"  Unconstrained 2-opt:         {tsp['tsp_unconstrained_miles']:,.1f} miles -> saves at least {tsp['saved_vs_unconstrained_lower_bound_miles']:,.1f} miles ({tsp['saved_vs_unconstrained_lower_bound_pct']:.1f}%)")
    print(f"  Net-Eastward-Shift Hops:     {tsp['net_eastward_shift_hops_count']} hops ({tsp['net_eastward_shift_hops_total_miles']:,.1f} mi total; {tsp['net_eastward_zonal_component_miles']:,.1f} mi pure eastward component)")


if __name__ == "__main__":
    main()
