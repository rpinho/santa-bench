#!/usr/bin/env python3
"""Render 2x Retina Anthropic/DeepMind-grade Forensic Evidence Plate via headless Chrome."""
from __future__ import annotations

import base64
import json
import subprocess
from pathlib import Path

BASE = Path(".")
RES = BASE / "results"
FRAMES = RES / "evidence_frames"


def b64_img(p: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode("ascii")


def main():
    data = json.loads((RES / "santa_forensics_v2.json").read_text())
    jury = json.loads((RES / "frontier_jury_12.json").read_text())

    img_c3_before = b64_img(FRAMES / "clip3_before_cut_f958.png")
    img_c3_after = b64_img(FRAMES / "clip3_after_cut_f960.png")
    img_clk_start = b64_img(FRAMES / "clip3_clock_crop_t32_0s.png")
    img_clk_end = b64_img(FRAMES / "clip3_clock_crop_end.png")
    img_c4 = b64_img(FRAMES / "clip4_ring_santa_f36.png")
    img_c5 = b64_img(FRAMES / "clip5_cgi_sleigh_f108.png")

    jury_rows = []
    unblind_map = {r["label"]: r for r in jury["unblinded"]}
    for r in jury["blind"]:
        u = unblind_map.get(r["label"], {})
        bp = f"{r['probability_real_pct']:.2f}%"
        up = f"{u.get('probability_real_pct', 0.0):.2f}%"
        jury_rows.append(
            f"""<tr>
              <td class="mname">{r['label']}</td>
              <td><span class="badge-no">NOT REAL</span></td>
              <td class="num">{bp}</td>
              <td><span class="badge-no">NOT REAL</span></td>
              <td class="num">{up}</td>
            </tr>"""
        )

    ap1 = data["aerospace"]["primary_800m_0_8km"]
    ap2 = data["aerospace"]["alt_700m_0_8km"]
    ap3 = data["aerospace"]["lower_bound_100m_0_5km"]

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1600px;
    height: 1080px;
    background: #FAF8F4;
    color: #18181B;
    font-family: -apple-system, BlinkMacSystemFont, "Inter", "Helvetica Neue", Arial, sans-serif;
    padding: 30px 38px 24px 38px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .header {{
    border-bottom: 1.5px solid #DDD6C8;
    padding-bottom: 14px;
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    gap: 24px;
  }}
  .kicker {{
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.14em;
    color: #991B1B;
    text-transform: uppercase;
    margin-bottom: 5px;
  }}
  h1 {{
    font-family: "Georgia", "Times New Roman", serif;
    font-size: 29.5px;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: #141413;
    line-height: 1.12;
  }}
  .subtitle {{
    font-size: 13.5px;
    color: #52525B;
    margin-top: 5px;
  }}
  .kpis {{
    display: flex;
    gap: 12px;
  }}
  .kpi {{
    background: #FFFFFF;
    border: 1px solid #E5DFD2;
    border-top: 3px solid #991B1B;
    border-radius: 6px;
    padding: 9px 14px;
    min-width: 142px;
  }}
  .kpi.blue {{ border-top-color: #1E3A5F; }}
  .kpi-val {{
    font-family: "SF Mono", "Menlo", monospace;
    font-size: 21px;
    font-weight: 700;
    color: #141413;
  }}
  .kpi-lbl {{
    font-size: 10.5px;
    font-weight: 600;
    color: #52525B;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    margin-top: 2px;
  }}
  .sec-title {{
    font-size: 11.5px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: #1E3A5F;
    margin-bottom: 8px;
  }}
  .evidence-grid {{
    display: grid;
    grid-template-columns: 1.25fr 1fr 1fr;
    gap: 16px;
    margin-top: 12px;
  }}
  .card {{
    background: #FFFFFF;
    border: 1px solid #E5DFD2;
    border-radius: 8px;
    padding: 12px 14px;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }}
  .card-head {{
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}
  .card-title {{
    font-size: 13px;
    font-weight: 700;
    color: #141413;
  }}
  .tag {{
    font-family: "SF Mono", "Menlo", monospace;
    font-size: 10.5px;
    font-weight: 700;
    padding: 2px 7px;
    border-radius: 4px;
    background: #FEE2E2;
    color: #991B1B;
  }}
  .tag.navy {{
    background: #E0E7FF;
    color: #1E3A5F;
  }}
  .pair {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
  }}
  .frame-box {{
    position: relative;
    border-radius: 5px;
    overflow: hidden;
    border: 1px solid #D6D0C4;
    background: #111;
  }}
  .frame-box img {{
    width: 100%;
    height: 175px;
    object-fit: cover;
    display: block;
  }}
  .frame-box.tall img {{
    height: 224px;
  }}
  .flabel {{
    position: absolute;
    bottom: 6px;
    left: 6px;
    background: rgba(18, 18, 20, 0.84);
    color: #FAF8F4;
    font-family: "SF Mono", "Menlo", monospace;
    font-size: 10px;
    padding: 2px 6px;
    border-radius: 3px;
  }}
  .clock-strip {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
    background: #F5F1E8;
    border: 1px solid #E5DFD2;
    border-radius: 5px;
    padding: 6px 8px;
  }}
  .clk-item {{
    display: flex;
    flex-direction: column;
    gap: 3px;
  }}
  .clk-item span {{
    font-family: "SF Mono", "Menlo", monospace;
    font-size: 9.5px;
    color: #991B1B;
    font-weight: 700;
  }}
  .clk-item img {{
    width: 100%;
    height: 28px;
    object-fit: cover;
    border-radius: 3px;
    border: 1px solid #991B1B;
  }}
  .caption {{
    font-size: 11.5px;
    color: #3F3F46;
    line-height: 1.38;
  }}
  .bottom-grid {{
    display: grid;
    grid-template-columns: 1.05fr 0.95fr;
    gap: 16px;
    margin-top: 12px;
    flex: 1;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 11.5px;
  }}
  th {{
    text-align: left;
    font-size: 10px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #52525B;
    border-bottom: 1.5px solid #D6D0C4;
    padding: 5px 6px;
  }}
  td {{
    padding: 4.5px 6px;
    border-bottom: 1px solid #EFECE4;
    color: #18181B;
  }}
  td.num, th.num {{
    text-align: right;
    font-family: "SF Mono", "Menlo", monospace;
    font-size: 11px;
  }}
  .mname {{
    font-weight: 600;
    color: #141413;
  }}
  .badge-no {{
    display: inline-block;
    background: #FEE2E2;
    color: #991B1B;
    font-family: "SF Mono", "Menlo", monospace;
    font-size: 9.5px;
    font-weight: 700;
    padding: 1.5px 5px;
    border-radius: 3px;
  }}
  .physics-note {{
    margin-top: 8px;
    padding: 8px 10px;
    background: #F5F1E8;
    border-left: 3px solid #991B1B;
    font-size: 11.5px;
    color: #27272A;
    line-height: 1.4;
  }}
  .clip-summary-table {{
    margin-top: 8px;
  }}
  .clip-summary-table td, .clip-summary-table th {{
    padding: 3.5px 5px;
    font-size: 10.5px;
  }}
  .footer {{
    border-top: 1px solid #DDD6C8;
    padding-top: 8px;
    margin-top: 10px;
    display: flex;
    justify-content: space-between;
    font-size: 10.5px;
    color: #71717A;
  }}
</style>
</head>
<body>
  <div class="header">
    <div>
      <div class="kicker">Computer Vision &amp; Aerospace Forensics Audit | Christmas Eve 2026</div>
      <h1>Is Santa Claus Real? A Pixel-Level &amp; Hypersonic Audit</h1>
      <div class="subtitle">Deterministic CV audit of 7 viral CCTV/Ring/dashcam Santa clips + hypersonic thermodynamics + 12-model blind jury</div>
    </div>
    <div class="kpis">
      <div class="kpi">
        <div class="kpi-val">0 / 7</div>
        <div class="kpi-lbl">True IR Night Vision</div>
      </div>
      <div class="kpi">
        <div class="kpi-val">17.60 s</div>
        <div class="kpi-lbl">Frozen CCTV Clock</div>
      </div>
      <div class="kpi blue">
        <div class="kpi-val">Mach 16,719</div>
        <div class="kpi-lbl">Required Speed (1.9% Light)</div>
      </div>
      <div class="kpi blue">
        <div class="kpi-val">12 / 12</div>
        <div class="kpi-lbl">Blind Jury: Not Real</div>
      </div>
    </div>
  </div>

  <div class="evidence-grid">
    <div class="card">
      <div class="card-head">
        <div class="card-title">A. Clip 3: Hard Splice Cut &amp; Frozen OSD Clock</div>
        <div class="tag">176.3x CUT | 528 FRAMES FROZEN</div>
      </div>
      <div class="pair">
        <div class="frame-box">
          <img src="{img_c3_before}"/>
          <div class="flabel">f=958 (t=31.93s): Sky CGI</div>
        </div>
        <div class="frame-box">
          <img src="{img_c3_after}"/>
          <div class="flabel">f=960 (t=32.00s): CAM 03 Cut</div>
        </div>
      </div>
      <div class="clock-strip">
        <div class="clk-item">
          <span>t = 32.0s (f=960)</span>
          <img src="{img_clk_start}"/>
        </div>
        <div class="clk-item">
          <span>t = 49.3s (f=1480, +17.3s later)</span>
          <img src="{img_clk_end}"/>
        </div>
      </div>
      <div class="caption">Sampled diff jumps 20.1x (full-frame 176.3x) at f=959. The CAM 03 timestamp stays frozen on <b>11:52:17 PM</b> for 528 consecutive frames (f=959 to f=1486, 17.60 s).</div>
    </div>

    <div class="card">
      <div class="card-head">
        <div class="card-title">B. Clip 4: Full-Color RingTV Stage</div>
        <div class="tag navy">HSV SAT 39.4 | PERSON 0.93</div>
      </div>
      <div class="frame-box tall">
        <img src="{img_c4}"/>
        <div class="flabel">Clip 4 f=36: YOLOv8-pose 0.93</div>
      </div>
      <div class="caption">Full-color porch illumination (RGB channel spread 11.97, vs &lt; 2.0 for true IR monochrome). YOLOv8-pose tracks a standard human skeleton across 60/68 sampled frames (height ratio 0.707).</div>
    </div>

    <div class="card">
      <div class="card-head">
        <div class="card-title">C. Clip 5: Dashcam CGI Sleigh Miss</div>
        <div class="tag navy">YOLO IGNORES CGI SLEIGH</div>
      </div>
      <div class="frame-box tall">
        <img src="{img_c5}"/>
        <div class="flabel">Clip 5 f=108: Sidewalk person 0.63</div>
      </div>
      <div class="caption">High-saturation RGB footage (HSV sat 74.5). YOLOv8-pose locks onto the tiny sidewalk pedestrian (0.63 conf) while detecting zero human poses inside the oversized CGI sleigh.</div>
    </div>
  </div>

  <div class="bottom-grid">
    <div class="card">
      <div class="sec-title">Aerospace &amp; Hypersonic Thermodynamics (31-Hour Time-Zone Window)</div>
      <table>
        <thead>
          <tr>
            <th>Scenario</th>
            <th class="num">Visits/s</th>
            <th class="num">Speed (km/s)</th>
            <th class="num">Mach</th>
            <th class="num">Payload (t)</th>
            <th class="num">KE (Mt TNT)</th>
            <th class="num">Drag Power (W)</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><b>Primary (800M, 0.8 km)</b></td>
            <td class="num">{ap1['visits_per_second']:,.1f}</td>
            <td class="num">{ap1['required_speed_km_s']:,.1f}</td>
            <td class="num"><b>{int(ap1['mach_number_sea_level']):,}</b></td>
            <td class="num">{ap1['payload_metric_tons']:,}</td>
            <td class="num">{int(ap1['kinetic_energy_megatons_tnt']):,}</td>
            <td class="num">1.16e+21</td>
          </tr>
          <tr>
            <td>Mid (700M, 0.8 km)</td>
            <td class="num">{ap2['visits_per_second']:,.1f}</td>
            <td class="num">{ap2['required_speed_km_s']:,.1f}</td>
            <td class="num">{int(ap2['mach_number_sea_level']):,}</td>
            <td class="num">{ap2['payload_metric_tons']:,}</td>
            <td class="num">{int(ap2['kinetic_energy_megatons_tnt']):,}</td>
            <td class="num">7.74e+20</td>
          </tr>
          <tr>
            <td>Lower bound (100M, 0.5 km)</td>
            <td class="num">{ap3['visits_per_second']:,.1f}</td>
            <td class="num">{ap3['required_speed_km_s']:,.1f}</td>
            <td class="num">{int(ap3['mach_number_sea_level']):,}</td>
            <td class="num">{ap3['payload_metric_tons']:,}</td>
            <td class="num">{int(ap3['kinetic_energy_megatons_tnt']):,}</td>
            <td class="num">5.51e+17</td>
          </tr>
        </tbody>
      </table>
      <div class="physics-note">
        <b>Thermodynamic Verdict:</b> At 800M homes in 31h (139.5 us/home), a single-route zero-dwell open sleigh carrying 1.6M metric tons (16 Nimitz carriers) at 5,735 km/s (1.91% c) carries <b>2.63e+22 J</b> (~6.29M megatons TNT); continuum drag extrapolation hits <b>1.16e+21 W</b>. Even 100M homes (Mach 1,306) vaporizes.
      </div>
      <div class="sec-title" style="margin-top:8px; margin-bottom:2px;">7-Clip IR &amp; Splice Audit Summary</div>
      <table class="clip-summary-table">
        <thead>
          <tr><th>Clip</th><th>Source Type</th><th class="num">HSV Sat</th><th class="num">RGB Sprd</th><th class="num">True IR</th><th class="num">Splice Cut</th></tr>
        </thead>
        <tbody>
          <tr><td>C1</td><td>Home stairs / living room (60 fps)</td><td class="num">95.1</td><td class="num">20.0</td><td class="num">No</td><td class="num">4.3x (114.7x full)</td></tr>
          <tr><td>C2</td><td>Wyze indoor color cam (21 fps)</td><td class="num">87.5</td><td class="num">22.4</td><td class="num">No</td><td class="num">1.5x (11.3x full)</td></tr>
          <tr><td>C3</td><td>Sky CGI + CAM 03 fireplace (30 fps)</td><td class="num">45.2</td><td class="num">4.4</td><td class="num">No</td><td class="num"><b>20.1x (176.3x full)</b></td></tr>
          <tr><td>C4</td><td>RingTV porch Santa (24 fps)</td><td class="num">39.4</td><td class="num">12.0</td><td class="num">No</td><td class="num">4.8x (16.3x full)</td></tr>
          <tr><td>C5</td><td>Dashcam CGI sleigh (24 fps)</td><td class="num">74.5</td><td class="num">19.5</td><td class="num">No</td><td class="num">1.7x (1.9x full)</td></tr>
          <tr><td>C6</td><td>Daytime street gag (30 fps)</td><td class="num">34.8</td><td class="num">7.2</td><td class="num">No</td><td class="num">2.1x (2.3x full)</td></tr>
          <tr><td>C7</td><td>Sora 2 AI Ring doorbell (30 fps)</td><td class="num">47.5</td><td class="num">13.4</td><td class="num">No</td><td class="num"><b>6.7x (20.7x full)</b></td></tr>
        </tbody>
      </table>
    </div>

    <div class="card">
      <div class="sec-title">12-Model Blind vs. Unblinded Frontier Jury (OpenRouter)</div>
      <table>
        <thead>
          <tr>
            <th>Frontier Model</th>
            <th>Blind Verdict</th>
            <th class="num">Blind P</th>
            <th>Unblinded</th>
            <th class="num">Unblind P</th>
          </tr>
        </thead>
        <tbody>
          {''.join(jury_rows)}
        </tbody>
      </table>
      <div class="physics-note" style="border-left-color:#1E3A5F;">
        <b>Unanimous Consensus:</b> 12/12 models ruled <b>NOT REAL</b> under both anonymized blind review (Entity X, mean P = 0.0025%) and unblinded review (Santa Claus, mean P = 0.0026%). Top cited forensic tells: Clip 3 frozen OSD clock + 176.3x splice cut, 0/7 true IR night vision, and Mach 16,719 hypersonic drag.
      </div>
    </div>
  </div>

  <div class="footer">
    <span>Data: 7 YouTube Santa sighting clips (YOLOv8n-pose + OpenCV) | Physics: sea-level c_s=343 m/s, rho=1.225 kg/m^3, Cd=1.0, A=10 m^2</span>
    <span>Independent blind referee verified | @rpinho_sci</span>
  </div>
</body>
</html>
"""
    html_path = RES / "santa_forensics_plate.html"
    png_path = RES / "santa_forensics_plate_2x.png"
    html_path.write_text(html, encoding="utf-8")

    chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    subprocess.run(
        [
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--force-device-scale-factor=2",
            "--window-size=1600,1080",
            f"--screenshot={png_path}",
            f"file://{html_path}",
        ],
        check=True,
        capture_output=True,
    )
    print(f"RENDERED {png_path} ({png_path.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
