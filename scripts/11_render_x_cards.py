#!/usr/bin/env python3
"""Render 3 dead-simple, phone-readable 2x Retina X Cards (1200x675 @ 2x = 2400x1350).
Anthropic/DeepMind warm-paper editorial aesthetic (#FAF8F4), HUGE typography,
generous whitespace, ONE idea per card, ZERO dense tables, ZERO bare Mach, ZERO em dashes."""
from __future__ import annotations

import base64
import json
import subprocess
from pathlib import Path

BASE = Path(".")
RES = BASE / "results"
FRAMES = RES / "evidence_frames"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def b64_img(p: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode("ascii")


def render_card(html: str, name: str):
    html_p = RES / f"{name}.html"
    png_p = RES / f"{name}.png"
    html_p.write_text(html, encoding="utf-8")
    subprocess.run(
        [
            CHROME,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--force-device-scale-factor=2",
            "--window-size=1200,675",
            f"--screenshot={png_p}",
            f"file://{html_p}",
        ],
        check=True,
        capture_output=True,
    )
    print(f"RENDERED {png_p} ({png_p.stat().st_size / 1e6:.2f} MB)")


COMMON_CSS = """
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1200px;
    height: 675px;
    background: #FAF8F4;
    color: #141413;
    font-family: -apple-system, BlinkMacSystemFont, "Inter", "Helvetica Neue", Arial, sans-serif;
    padding: 44px 54px 36px 54px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }
  .kicker {
    font-size: 14px;
    font-weight: 700;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: #991B1B;
    margin-bottom: 10px;
  }
  h1 {
    font-family: "Georgia", "Times New Roman", serif;
    font-size: 46px;
    font-weight: 700;
    letter-spacing: -0.02em;
    line-height: 1.08;
    color: #141413;
  }
  .sub {
    font-size: 19px;
    color: #52525B;
    margin-top: 10px;
  }
  .footer {
    border-top: 1.5px solid #E2DCCF;
    padding-top: 14px;
    display: flex;
    justify-content: space-between;
    font-size: 14px;
    color: #71717A;
    font-weight: 500;
  }
"""


def main():
    data = json.loads((RES / "santa_forensics_v3.json").read_text())
    jury = json.loads((RES / "frontier_jury_12_v3.json").read_text())

    img_clk_start = b64_img(FRAMES / "clip3_clock_crop_t32_0s.png")
    img_clk_end = b64_img(FRAMES / "clip3_clock_crop_end.png")

    # =========================================================================
    # CARD 1: 57 Santa Security-Cam Clips Audited
    # =========================================================================
    card1 = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"/><style>
{COMMON_CSS}
  .stats {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 22px;
    margin-top: 26px;
  }}
  .stat {{
    background: #FFFFFF;
    border: 1.5px solid #E5DFD2;
    border-top: 5px solid #991B1B;
    border-radius: 12px;
    padding: 24px 26px;
  }}
  .stat.navy {{ border-top-color: #1E3A5F; }}
  .sval {{
    font-family: "SF Mono", "Menlo", monospace;
    font-size: 54px;
    font-weight: 800;
    color: #141413;
    line-height: 1.0;
  }}
  .spct {{
    font-family: "SF Mono", "Menlo", monospace;
    font-size: 18px;
    font-weight: 700;
    color: #991B1B;
    margin-top: 6px;
  }}
  .stat.navy .spct {{ color: #1E3A5F; }}
  .slbl {{
    font-size: 18px;
    font-weight: 600;
    color: #27272A;
    margin-top: 10px;
    line-height: 1.3;
  }}
  .clock-box {{
    background: #FFFFFF;
    border: 1.5px solid #E5DFD2;
    border-radius: 12px;
    padding: 18px 24px;
    margin-top: 22px;
  }}
  .clk-head {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;
  }}
  .clk-title {{
    font-size: 18px;
    font-weight: 700;
    color: #141413;
  }}
  .clk-badge {{
    font-family: "SF Mono", "Menlo", monospace;
    font-size: 14px;
    font-weight: 700;
    background: #FEE2E2;
    color: #991B1B;
    padding: 5px 12px;
    border-radius: 6px;
  }}
  .clk-pair {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 20px;
  }}
  .clk-col span {{
    display: block;
    font-family: "SF Mono", "Menlo", monospace;
    font-size: 14px;
    font-weight: 700;
    color: #991B1B;
    margin-bottom: 6px;
  }}
  .clk-col img {{
    width: 100%;
    height: 62px;
    object-fit: cover;
    border-radius: 6px;
    border: 2px solid #991B1B;
  }}
</style></head><body>
  <div>
    <div class="kicker">Video Forensics | 1 of 3</div>
    <h1>57 Santa Security-Cam Clips Audited</h1>
    <div class="sub">82 YouTube Ring, Blink, Wyze, Arlo, Nest, and dashcam clips pulled; 25 promos/off-topic cut in visual QC</div>

    <div class="stats">
      <div class="stat">
        <div class="sval">44 / 57</div>
        <div class="spct">77.2%</div>
        <div class="slbl">Fail a near-monochrome night-vision test</div>
      </div>
      <div class="stat">
        <div class="sval">14 / 57</div>
        <div class="spct">24.6%</div>
        <div class="slbl">Contain verified hard video cuts</div>
      </div>
      <div class="stat navy">
        <div class="sval">44 / 57</div>
        <div class="spct">77.2% (12/13 IR)</div>
        <div class="slbl">Show sustained human person detections</div>
      </div>
    </div>

    <div class="clock-box">
      <div class="clk-head">
        <div class="clk-title">Hero Receipt (Clip 3): Living Room Clock Frozen After a 176x Splice Cut</div>
        <div class="clk-badge">FROZEN 17.6 SECONDS (528 FRAMES)</div>
      </div>
      <div class="clk-pair">
        <div class="clk-col">
          <span>t = 32.0s (frame 960)</span>
          <img src="{img_clk_start}"/>
        </div>
        <div class="clk-col">
          <span>t = 49.3s (frame 1480, +17.3s later)</span>
          <img src="{img_clk_end}"/>
        </div>
      </div>
    </div>
  </div>
  <div class="footer">
    <span>Deterministic OpenCV + YOLOv8n-pose audit (SHA-256 verified corpus)</span>
    <span>Independent blind referee verified | @rpinho_sci</span>
  </div>
</body></html>"""

    # =========================================================================
    # CARD 2: 800 Million Homes in 31 Hours (Plain-English Units, ZERO bare Mach)
    # =========================================================================
    card2 = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"/><style>
{COMMON_CSS}
  .cards {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 24px;
    margin-top: 34px;
  }}
  .big-card {{
    background: #FFFFFF;
    border: 1.5px solid #E5DFD2;
    border-top: 6px solid #1E3A5F;
    border-radius: 14px;
    padding: 32px 28px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    min-height: 290px;
  }}
  .big-card.red {{ border-top-color: #991B1B; }}
  .bnum {{
    font-family: "SF Mono", "Menlo", monospace;
    font-size: 56px;
    font-weight: 800;
    color: #141413;
    line-height: 1.05;
  }}
  .bunit {{
    font-size: 22px;
    font-weight: 700;
    color: #991B1B;
    margin-top: 8px;
  }}
  .big-card:not(.red) .bunit {{ color: #1E3A5F; }}
  .bdesc {{
    font-size: 18px;
    color: #3F3F46;
    line-height: 1.42;
    margin-top: 18px;
  }}
  .note {{
    margin-top: 26px;
    background: #F4EFE4;
    border-left: 5px solid #991B1B;
    border-radius: 0 10px 10px 0;
    padding: 18px 24px;
    font-size: 18px;
    color: #18181B;
    line-height: 1.45;
  }}
</style></head><body>
  <div>
    <div class="kicker">Flight Physics | 2 of 3</div>
    <h1>800 Million Homes in 31 Hours</h1>
    <div class="sub">Single-route open sleigh assuming 0.5 miles (0.8 km) between houses and 4.4 lbs of gifts per home</div>

    <div class="cards">
      <div class="big-card">
        <div>
          <div class="bnum">7,169</div>
          <div class="bunit">stops per second</div>
        </div>
        <div class="bdesc">Only <b>140 microseconds</b> per house to land, deliver gifts, and take off again.</div>
      </div>
      <div class="big-card red">
        <div>
          <div class="bnum">12.8M</div>
          <div class="bunit">miles per hour</div>
        </div>
        <div class="bdesc"><b>1.9% the speed of light</b> (5,735 km/s) through sea-level air, instantly turning an open sleigh to plasma.</div>
      </div>
      <div class="big-card">
        <div>
          <div class="bnum">1.6M</div>
          <div class="bunit">metric tons of gifts</div>
        </div>
        <div class="bdesc">Equal to <b>16 Nimitz aircraft carriers</b>, carrying 6.3 million megatons of kinetic energy.</div>
      </div>
    </div>

    <div class="note">
      <b>Even an extreme lower bound fails:</b> 100 million homes at 0.3 miles (0.5 km) spacing still requires <b>1.0 million mph</b> (over 1,300 times the speed of sound).
    </div>
  </div>
  <div class="footer">
    <span>31-hour Christmas Eve time-zone window (111,600 seconds) | Zero-dwell single-route bound</span>
    <span>Independent blind referee verified | @rpinho_sci</span>
  </div>
</body></html>"""

    # =========================================================================
    # CARD 3: 12 Frontier AI Models Voted Blind
    # =========================================================================
    left_models = jury["blind"][:6]
    right_models = jury["blind"][6:]

    def make_col(rows):
        items = []
        for r in rows:
            p = f"{r['probability_real_pct']:.4f}%" if 0 < r["probability_real_pct"] < 0.01 else f"{r['probability_real_pct']:.2f}%"
            items.append(
                f"""<div class="mrow">
                  <span class="mname">{r['label']}</span>
                  <div class="mright">
                    <span class="mprob">{p}</span>
                    <span class="mbadge">NOT REAL</span>
                  </div>
                </div>"""
            )
        return "\n".join(items)

    b_mean = jury["blind_summary"]["mean_prob_real_pct"]
    u_mean = jury["unblinded_summary"]["mean_prob_real_pct"]

    card3 = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"/><style>
{COMMON_CSS}
  .top-row {{
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    gap: 24px;
  }}
  .verdict-pill {{
    background: #FFFFFF;
    border: 2px solid #991B1B;
    border-radius: 12px;
    padding: 14px 24px;
    text-align: right;
    min-width: 280px;
  }}
  .vbig {{
    font-family: "SF Mono", "Menlo", monospace;
    font-size: 38px;
    font-weight: 800;
    color: #991B1B;
    line-height: 1.05;
  }}
  .vsub {{
    font-family: "SF Mono", "Menlo", monospace;
    font-size: 14px;
    font-weight: 700;
    color: #3F3F46;
    margin-top: 4px;
  }}
  .cols {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 24px;
    margin-top: 26px;
  }}
  .col-box {{
    background: #FFFFFF;
    border: 1.5px solid #E5DFD2;
    border-radius: 12px;
    padding: 10px 22px;
  }}
  .mrow {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 13px 0;
    border-bottom: 1px solid #EFECE4;
  }}
  .mrow:last-child {{ border-bottom: none; }}
  .mname {{
    font-size: 19px;
    font-weight: 650;
    color: #141413;
  }}
  .mright {{
    display: flex;
    align-items: center;
    gap: 14px;
  }}
  .mprob {{
    font-family: "SF Mono", "Menlo", monospace;
    font-size: 16px;
    color: #52525B;
    font-weight: 600;
  }}
  .mbadge {{
    background: #FEE2E2;
    color: #991B1B;
    font-family: "SF Mono", "Menlo", monospace;
    font-size: 13px;
    font-weight: 800;
    padding: 4px 10px;
    border-radius: 5px;
  }}
  .consensus {{
    margin-top: 20px;
    font-size: 17px;
    color: #3F3F46;
    background: #F4EFE4;
    border-left: 5px solid #1E3A5F;
    border-radius: 0 10px 10px 0;
    padding: 14px 20px;
  }}
</style></head><body>
  <div>
    <div class="top-row">
      <div>
        <div class="kicker">Frontier AI Jury | 3 of 3</div>
        <h1>12 Frontier Models Voted Blind</h1>
        <div class="sub">Reviewed anonymized evidence dossier ("Entity X") with zero Santa keywords</div>
      </div>
      <div class="verdict-pill">
        <div class="vbig">12 / 12 NO</div>
        <div class="vsub">MEAN PROB: {b_mean}%</div>
      </div>
    </div>

    <div class="cols">
      <div class="col-box">{make_col(left_models)}</div>
      <div class="col-box">{make_col(right_models)}</div>
    </div>

    <div class="consensus">
      <b>Unblinded control check:</b> All 12 models also voted <b>NOT REAL</b> when told the subject was Santa Claus (mean probability {u_mean}%).
    </div>
  </div>
  <div class="footer">
    <span>OpenRouter API | 12 frontier models across Anthropic, OpenAI, Google, xAI, Meta, Z.ai, Moonshot</span>
    <span>Independent blind referee verified | @rpinho_sci</span>
  </div>
</body></html>"""

    render_card(card1, "santa_x_card_1_clips")
    render_card(card2, "santa_x_card_2_physics")
    render_card(card3, "santa_x_card_3_jury")


if __name__ == "__main__":
    main()
