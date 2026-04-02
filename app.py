"""
Vital Connect · ICU Risk Assessment Dashboard
Pixel-matched to clinical screenshot layout:
- Spotlight cards with left accent border and large number
- Patient list (left) + detail panel (right) side by side
- Detail: vitals row → trajectory chart (full width) → features chart (full width) → thresholds
"""
import streamlit as st
import plotly.graph_objects as go
import json
import time
from datetime import datetime

st.set_page_config(page_title="Vital Connect · ICU Risk", page_icon="♥",
                   layout="wide", initial_sidebar_state="collapsed")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@300;400;500&display=swap');
html,body,[class*="css"]{font-family:'IBM Plex Sans',sans-serif;}
.stApp{background:#0f1117;}
#MainMenu,footer,header{visibility:hidden;}
.block-container{padding:0!important;max-width:100%!important;}

/* ── Topbar ── */
.topbar{display:flex;align-items:center;justify-content:space-between;
  padding:10px 20px;background:#141820;border-bottom:1px solid #22283a;}
.topbar-left{display:flex;align-items:center;gap:14px;}
.topbar-logo-text{font-family:'IBM Plex Mono',monospace;font-size:15px;font-weight:600;
  color:#e2e8f0;letter-spacing:1px;line-height:1;}
.topbar-sub{font-family:'IBM Plex Sans',sans-serif;font-size:11px;font-weight:300;
  color:#4a5568;letter-spacing:2px;text-transform:uppercase;margin-top:2px;}
.topbar-divider{width:1px;height:36px;background:#22283a;margin:0 4px;}
.topbar-right{font-family:'IBM Plex Mono',monospace;font-size:12px;color:#4a5568;
  display:flex;align-items:center;gap:14px;}
.live-pill{background:#0a1f10;border:1px solid #1a4a28;border-radius:3px;
  padding:3px 10px;color:#2ea043;font-size:11px;letter-spacing:1px;font-weight:500;}

/* ── Spotlight cards ── */
.sp-row{display:grid;grid-template-columns:repeat(4,1fr);border-bottom:1px solid #22283a;}
.sp-card{padding:18px 24px 16px;background:#141820;border-right:1px solid #22283a;position:relative;}
.sp-card:last-child{border-right:none;}
.sp-accent{position:absolute;left:0;top:0;bottom:0;width:3px;}
.sp-label{font-family:'IBM Plex Mono',monospace;font-size:11px;font-weight:500;
  letter-spacing:2.5px;text-transform:uppercase;color:#718096;margin-bottom:8px;}
.sp-number{font-family:'IBM Plex Mono',monospace;font-size:48px;font-weight:600;
  line-height:1;margin-bottom:6px;}
.sp-sub{font-family:'IBM Plex Mono',monospace;font-size:11px;color:#4a5568;letter-spacing:.5px;}

/* ── Patient list header ── */
.list-hdr{padding:9px 14px;border-bottom:1px solid #22283a;
  font-family:'IBM Plex Mono',monospace;font-size:11px;color:#718096;
  letter-spacing:1.5px;display:flex;align-items:center;gap:7px;}
.ldot{width:7px;height:7px;border-radius:50%;background:#2ea043;
  animation:pulse 2s infinite;flex-shrink:0;display:inline-block;}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.25}}

/* ── Patient table ── */
.ptable{width:100%;border-collapse:collapse;}
.ptable th{padding:8px 12px;font-family:'IBM Plex Mono',monospace;font-size:11px;
  color:#718096;text-align:left;border-bottom:1px solid #1a2030;
  letter-spacing:.5px;background:#0f1117;}
.ptable td{padding:9px 12px;font-family:'IBM Plex Mono',monospace;
  font-size:13px;border-bottom:1px solid #141c2a;color:#c4cad6;}
.ptable tr:hover td{background:#141c28;}

/* ── Risk badges ── */
.rbadge{display:inline-block;padding:3px 8px;border-radius:3px;
  font-size:11px;font-weight:600;letter-spacing:.3px;}
.rb-CRITICAL{background:#2d0a0a;color:#fc8181;border:1px solid #522020;}
.rb-HIGH    {background:#2d1500;color:#f6ad55;border:1px solid #52310a;}
.rb-ALERT   {background:#1e1800;color:#ecc94b;border:1px solid #3d3210;}
.rb-MONITOR {background:#062010;color:#48bb78;border:1px solid #0f3a22;}

/* ── Delta + actual ── */
.du{color:#fc8181;font-size:13px;} .dd{color:#48bb78;font-size:13px;} .dn{color:#3d4a5c;}
.apos{color:#fc8181;font-size:11px;font-weight:500;}
.aneg{color:#48bb78;font-size:11px;font-weight:500;}

/* ── Detail panel ── */
.det-hdr{padding:14px 4px 12px;border-bottom:1px solid #22283a;}
.det-title{font-family:'IBM Plex Mono',monospace;font-size:20px;font-weight:600;
  color:#e2e8f0;margin-bottom:5px;}
.det-meta{font-size:13px;color:#718096;line-height:1.6;}

/* ── Vitals row ── */
.vrow{display:grid;grid-template-columns:repeat(6,1fr);gap:1px;
  background:#22283a;border-top:1px solid #22283a;border-bottom:1px solid #22283a;margin:10px 0 0;}
.vcard{background:#141820;padding:13px 6px;text-align:center;}
.vlabel{font-family:'IBM Plex Mono',monospace;font-size:10px;color:#4a5568;
  letter-spacing:1.5px;text-transform:uppercase;margin-bottom:5px;}
.vval{font-family:'IBM Plex Mono',monospace;font-size:24px;font-weight:600;color:#e2e8f0;line-height:1;}
.vval.warn{color:#f6ad55;} .vval.crit{color:#fc8181;}
.vunit{font-size:11px;color:#4a5568;margin-top:3px;}
.vlev{font-family:'IBM Plex Mono',monospace;font-size:11px;margin-top:2px;}

/* ── Section labels ── */
.slabel{font-family:'IBM Plex Mono',monospace;font-size:11px;color:#4a5568;
  letter-spacing:2px;text-transform:uppercase;padding:10px 0 3px;}

/* ── Threshold rows ── */
.trow{display:flex;align-items:center;gap:10px;padding:10px 0;border-bottom:1px solid #141c28;}
.trow:last-child{border:none;}
.tdot{width:9px;height:9px;border-radius:50%;flex-shrink:0;}
.tname{font-family:'IBM Plex Mono',monospace;font-size:12px;color:#718096;flex:1;}
.tstat{font-family:'IBM Plex Mono',monospace;font-size:13px;font-weight:600;}

/* ── Dataframe dark theme ── */
[data-testid="stDataFrame"]{background:#0f1117 !important;}
[data-testid="stDataFrame"] iframe{background:#0f1117 !important;}
[data-testid="stDataFrame"] > div{background:#0f1117 !important;}

/* ── Threshold scale bar ── */
.scale-wrap{padding:12px 20px 0;border-bottom:1px solid #22283a;background:#141820;}
.scale-bar-row{display:flex;align-items:center;gap:0;height:28px;border-radius:4px;overflow:hidden;margin:0 0 6px;}
.scale-seg{height:100%;display:flex;align-items:center;justify-content:center;
  font-family:'IBM Plex Mono',monospace;font-size:10px;font-weight:500;letter-spacing:0.5px;}
.scale-labels{display:flex;justify-content:space-between;padding:0 0 4px;
  font-family:'IBM Plex Mono',monospace;font-size:10px;color:#4a5568;}
.scale-title{font-family:'IBM Plex Mono',monospace;font-size:10px;color:#718096;
  letter-spacing:2px;text-transform:uppercase;margin-bottom:6px;}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

SEP  = 0.414
HIGH = 0.60
CRIT = 0.80
COLS = {"CRITICAL": "#fc8181", "HIGH": "#f6ad55", "ALERT": "#ecc94b", "MONITOR": "#48bb78"}
PB   = dict(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="IBM Plex Mono,monospace", color="#4a5568", size=10),
            showlegend=False)


def load_pts(path="synthetic_patients.json"):
    with open(path) as f:
        raw = json.load(f)
    for p in raw:
        s = p["sepsis_score"]
        p["lv"] = ("CRITICAL" if s >= CRIT else
                   "HIGH"     if s >= HIGH else
                   "ALERT"    if s >= SEP  else "MONITOR")
        p["pid"] = "PT-" + str(p["stay_id"])[-4:]
    raw.sort(key=lambda x: x["overall_risk"], reverse=True)
    return raw


def lc(lv):
    return COLS.get(lv, "#718096")


def vstatus(k, v):
    try:
        v = float(v)
    except Exception:
        return ""
    crit = {"hr": (v > 140 or v < 40), "sbp": (v < 80), "spo2": (v < 90),
            "temp": (v > 40), "rr": (v > 35)}.get(k, False)
    warn = {"hr": (v > 120 or v < 50), "sbp": (v < 90 or v > 160), "spo2": (v < 94),
            "temp": (v > 38.5 or v < 36), "rr": (v > 25 or v < 8), "map": (v < 65)}.get(k, False)
    return "crit" if crit else "warn" if warn else ""


def hex_to_rgba(h, alpha):
    """Convert 6-digit hex + alpha float to rgba() string for Plotly."""
    h = h.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{alpha})"


def traj_fig(traj, lv, t_crit_v=0.80, t_high_v=0.60, t_alert_v=0.414):
    col = lc(lv)
    hrs = list(range(-len(traj) + 1, 1))
    fig = go.Figure()
    for t, tc, alpha in [
        (t_crit_v,  "#fc8181", 0.10),
        (t_high_v,  "#f6ad55", 0.08),
        (t_alert_v, "#ecc94b", 0.06),
    ]:
        fig.add_hrect(y0=t, y1=1, fillcolor=hex_to_rgba(tc, alpha), line_width=0)
    for t, lb, tc in [
        (t_crit_v,  "Critical", "#fc8181"),
        (t_high_v,  "High",     "#f6ad55"),
        (t_alert_v, "Alert",    "#ecc94b"),
    ]:
        fig.add_hline(y=t, line_dash="dot", line_color=tc, line_width=1, opacity=0.5,
                      annotation_text=lb, annotation_position="right",
                      annotation_font_size=9, annotation_font_color=tc)
    fig.add_trace(go.Scatter(
        x=hrs, y=traj, mode="lines+markers",
        line=dict(color=col, width=2.5), marker=dict(size=5, color=col),
        fill="tozeroy", fillcolor=hex_to_rgba(col, 0.12),
        hovertemplate="Hour %{x}: %{y:.3f}<extra></extra>",
    ))
    fig.update_layout(
        **PB, height=200,
        margin=dict(l=8, r=52, t=6, b=34),
        xaxis=dict(gridcolor="#1a2235", zeroline=False, tickfont=dict(size=9),
                   title=dict(text="hours relative to now", font=dict(size=9, color="#334155"))),
        yaxis=dict(range=[0, 1], gridcolor="#1a2235", tickfont=dict(size=9), dtick=0.2),
    )
    return fig


def feat_fig(feats):
    if not feats:
        return None
    nm = [f["name"]   for f in feats][::-1]
    wt = [f["weight"] for f in feats][::-1]
    mx = max(wt)
    fig = go.Figure(go.Bar(
        x=wt, y=nm, orientation="h",
        marker=dict(color=["#6366f1" if w == mx else "#4338ca" for w in wt], line=dict(width=0)),
        hovertemplate="%{y}: %{x:.4f}<extra></extra>",
    ))
    fig.update_layout(
        **PB, height=200,
        margin=dict(l=8, r=14, t=6, b=34),
        xaxis=dict(gridcolor="#1a2235", tickfont=dict(size=9),
                   title=dict(text="VSN weight", font=dict(size=9, color="#334155"))),
        yaxis=dict(gridcolor="#1a2235", tickfont=dict(size=10, color="#c4cad8")),
    )
    return fig


# ── Load ──────────────────────────────────────────────────────────────────────
raw_pts = load_pts()

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### Vital Connect")

    st.markdown("**Filter & Sort**")
    fl = st.multiselect("Levels", ["CRITICAL","HIGH","ALERT","MONITOR"],
                        default=["CRITICAL","HIGH","ALERT","MONITOR"])
    sb = st.selectbox("Sort by", ["Overall risk","Sepsis score","Mortality score"])
    ms = st.slider("Min score", 0.0, 1.0, 0.0, 0.05)

    st.divider()

    st.markdown("**Risk Weights**")
    st.caption("Sepsis + Mortality = 100%")
    sep_w  = st.slider("Sepsis weight (%)", 0, 100, 55, 5)
    mort_w = 100 - sep_w
    c1, c2 = st.columns(2)
    c1.metric("Sepsis",    str(sep_w)  + "%")
    c2.metric("Mortality", str(mort_w) + "%")
    st.caption("Overall = Sep x " + str(round(sep_w/100,2)) + " + Mort x " + str(round(mort_w/100,2)))

    if st.button("Reset weights", use_container_width=True):
        st.rerun()

    st.divider()

    st.markdown("**Alert Thresholds**")
    st.caption("Drag to adjust trigger levels.")
    t_alert = st.slider("Alert threshold",        0.10, 0.79, 0.414, 0.01)
    t_high  = st.slider("High risk threshold",    round(t_alert+0.01,2), 0.89, max(0.60, round(t_alert+0.01,2)), 0.01)
    t_crit  = st.slider("Critical threshold",     round(t_high+0.01,2),  0.99, max(0.80, round(t_high+0.01,2)),  0.01)

    for thresh, label, tc in [
        (t_crit,  "Critical",  "#fc8181"),
        (t_high,  "High risk", "#f6ad55"),
        (t_alert, "Alert",     "#ecc94b"),
    ]:
        st.markdown(
            "<span style='color:" + tc + ";font-family:monospace;font-size:12px'>"
            + label + "</span>"
            + "<span style='color:#718096;font-family:monospace;font-size:12px;float:right'>"
            + " >= " + str(round(thresh,3)) + "</span>",
            unsafe_allow_html=True,
        )

    if st.button("Reset thresholds", use_container_width=True):
        st.rerun()

    st.divider()
    st.caption("TFT · MIMIC-IV · AUROC 0.855 · AUPRC 0.740")

# ── Apply weights + thresholds to patient list ────────────────────────────────
sw  = sep_w  / 100.0
mw  = mort_w / 100.0
pts = []
for _p in raw_pts:
    _p = dict(_p)
    s  = _p["sepsis_score"]
    m  = _p.get("mortality_score", s)
    _p["overall_risk"] = round(s * sw + m * mw, 4)
    _p["lv"] = ("CRITICAL" if _p["overall_risk"] >= t_crit  else
                "HIGH"     if _p["overall_risk"] >= t_high  else
                "ALERT"    if _p["overall_risk"] >= t_alert else "MONITOR")
    pts.append(_p)
pts.sort(key=lambda x: x["overall_risk"], reverse=True)

sk  = {"Overall risk":"overall_risk","Sepsis score":"sepsis_score",
       "Mortality score":"mortality_score"}[sb]
fil = [p for p in pts if p["lv"] in fl and p[sk] >= ms]
fil.sort(key=lambda x: x[sk], reverse=True)

# ── Top bar with embedded SVG logo ───────────────────────────────────────────
now = datetime.now().strftime("%Y-%m-%d &nbsp; %H:%M:%S")

LOGO_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 110" '
    'width="392" height="77" style="display:block">'
    '<rect width="560" height="110" fill="#1a2235" rx="10"/>'
    '<rect x="1" y="1" width="558" height="108" rx="9" '
    'fill="none" stroke="#2a3a55" stroke-width="1.5"/>'
    # ECG heartbeat — baseline y=58, QRS peak y=10, spans x=10..130
    '<polyline points="'
    '10,58 26,58 31,53 36,58 41,58 46,70 54,10 59,82 64,58 72,58 '
    '78,48 83,46 88,48 94,58 112,58 130,58'
    '" '
    'fill="none" stroke="#fc8181" stroke-width="2.5" '
    'stroke-linecap="round" stroke-linejoin="round"/>'
    # QRS peak dot
    '<circle cx="54" cy="10" r="3.5" fill="#fc8181" opacity="0.95"/>'
    '<circle cx="54" cy="10" r="7"   fill="none" stroke="#fc8181" stroke-width="1" opacity="0.3"/>'
    # Vertical divider
    '<line x1="142" y1="14" x2="142" y2="96" stroke="#2a3a55" stroke-width="1.2"/>'
    # VITAL — large
    '<text x="158" y="48" font-family="IBM Plex Mono,Courier New,monospace" '
    'font-size="22" font-weight="600" letter-spacing="3" fill="#e2e8f0">VITAL</text>'
    # CONNECT — accent colour
    '<text x="158" y="72" font-family="IBM Plex Mono,Courier New,monospace" '
    'font-size="22" font-weight="600" letter-spacing="3" fill="#fc8181">CONNECT</text>'
    # Divider under wordmark
    '<line x1="158" y1="80" x2="540" y2="80" stroke="#2a3a55" stroke-width="0.8"/>'
    # Tagline — larger and clearer
    '<text x="159" y="95" font-family="IBM Plex Sans,Helvetica Neue,sans-serif" '
    'font-size="11" font-weight="400" letter-spacing="3.5" fill="#718096">'
    'ICU RISK ASSESSMENT</text>'
    '</svg>'
)

st.markdown(
    '<div class="topbar"><div class="topbar-left">'
    + LOGO_SVG
    + '</div><div class="topbar-right">'
    + '<span>' + now + '</span>'
    + '<span class="live-pill">&#9679; LIVE</span>'
    + '</div></div>',
    unsafe_allow_html=True,
)

# ── Threshold selector + visual scale ───────────────────────────────────────
sc1, sc2, sc3 = st.columns([1, 2, 1])
with sc1:
    st.markdown(
        '<div style="font-family:IBM Plex Mono,monospace;font-size:10px;color:#718096;'
        'letter-spacing:2px;text-transform:uppercase;padding:14px 0 4px">'
        'RISK THRESHOLD</div>',
        unsafe_allow_html=True,
    )
with sc2:
    preset_map = {"0.20": 0.20, "0.30": 0.30, "0.414 (default)": 0.414,
                  "0.50": 0.50, "0.60": 0.60, "0.70": 0.70, "0.80": 0.80}
    preset_labels = list(preset_map.keys())
    default_idx   = preset_labels.index("0.414 (default)")
    chosen_preset = st.select_slider(
        "Threshold",
        options=preset_labels,
        value=preset_labels[default_idx],
        label_visibility="collapsed",
    )
    single_thresh = preset_map[chosen_preset]
with sc3:
    custom_thresh = st.number_input(
        "Custom",
        min_value=0.01, max_value=0.99,
        value=float(single_thresh), step=0.01, format="%.3f",
        label_visibility="collapsed",
        key="custom_thresh_input",
    )
    # Custom value overrides preset if user changed it
    if abs(custom_thresh - single_thresh) > 0.001:
        single_thresh = round(custom_thresh, 3)

# Visual scale bar
seg_monitor  = int(single_thresh * 100)
seg_critical = 100 - seg_monitor

# ── Two spotlight cards: Critical >= threshold, Monitor < threshold ───────────
# Single threshold value used for both cards
n_critical = sum(1 for p in pts if p["overall_risk"] >= single_thresh)
n_monitor  = sum(1 for p in pts if p["overall_risk"] <  single_thresh)
n_total    = len(pts)

cards_html = (
    '<div style="display:grid;grid-template-columns:1fr 1fr;border-bottom:1px solid #22283a;">'
    '<div style="padding:20px 32px 18px;background:#141820;border-right:1px solid #22283a;position:relative;">'
    '<div style="position:absolute;left:0;top:0;bottom:0;width:4px;background:#e53e3e"></div>'
    '<div style="font-family:IBM Plex Mono,monospace;font-size:12px;font-weight:500;'
    'letter-spacing:2.5px;text-transform:uppercase;color:#718096;margin-bottom:10px">CRITICAL</div>'
    '<div style="font-family:IBM Plex Mono,monospace;font-size:68px;font-weight:600;'
    'line-height:1;color:#e53e3e;margin-bottom:8px">' + str(n_critical) + '</div>'
    '<div style="font-family:IBM Plex Mono,monospace;font-size:12px;color:#4a5568">'
    'Overall score &ge; ' + str(round(single_thresh, 3)) + '</div>'
    '</div>'
    '<div style="padding:20px 32px 18px;background:#141820;position:relative;">'
    '<div style="position:absolute;left:0;top:0;bottom:0;width:4px;background:#276749"></div>'
    '<div style="font-family:IBM Plex Mono,monospace;font-size:12px;font-weight:500;'
    'letter-spacing:2.5px;text-transform:uppercase;color:#718096;margin-bottom:10px">MONITOR</div>'
    '<div style="font-family:IBM Plex Mono,monospace;font-size:68px;font-weight:600;'
    'line-height:1;color:#2ea043;margin-bottom:8px">' + str(n_monitor) + '</div>'
    '<div style="font-family:IBM Plex Mono,monospace;font-size:12px;color:#4a5568">'
    'Overall score &lt; ' + str(round(single_thresh, 3)) + '</div>'
    '</div>'
    '</div>'
)
st.markdown(cards_html, unsafe_allow_html=True)
scale_html = (
    '<div style="padding:8px 20px 14px;border-bottom:1px solid #22283a;background:#141820;">'
    '<div style="display:flex;align-items:stretch;height:26px;border-radius:4px;overflow:hidden;margin-bottom:5px">'
    '<div style="width:' + str(seg_monitor)  + '%;background:#062010;display:flex;align-items:center;'
    'justify-content:center;font-family:IBM Plex Mono,monospace;font-size:10px;'
    'font-weight:500;color:#2ea043;letter-spacing:0.5px">MONITOR</div>'
    '<div style="width:' + str(seg_critical) + '%;background:#3d0a0a;display:flex;align-items:center;'
    'justify-content:center;font-family:IBM Plex Mono,monospace;font-size:10px;'
    'font-weight:500;color:#fc8181;letter-spacing:0.5px">CRITICAL</div>'
    '</div>'
    '<div style="display:flex;justify-content:space-between;'
    'font-family:IBM Plex Mono,monospace;font-size:10px;color:#4a5568">'
    '<span>0.0 &mdash; low risk</span>'
    '<span style="color:#e2e8f0;font-weight:500">threshold: ' + str(round(single_thresh,3)) + '</span>'
    '<span>1.0 &mdash; high risk</span>'
    '</div>'
    '</div>'
)
st.markdown(scale_html, unsafe_allow_html=True)

# ── Two-column body ────────────────────────────────────────────────────────────
lcol, rcol = st.columns([1.9, 1.8], gap="small")

# ── LEFT: list ────────────────────────────────────────────────────────────────
with lcol:
    import pandas as pd

    st.markdown(
        '<div class="list-hdr"><div class="ldot"></div>'
        + str(len(fil)) + ' PATIENTS &nbsp;·&nbsp; click a row to view</div>',
        unsafe_allow_html=True,
    )

    # Default selected patient
    if "selected_pid" not in st.session_state or st.session_state["selected_pid"] not in [p["pid"] for p in fil]:
        st.session_state["selected_pid"] = fil[0]["pid"] if fil else None

    def delta_str(sd):
        if sd > 0.005:  return "+" + str(round(sd, 3))
        if sd < -0.005: return str(round(sd, 3))
        return "→"

    df_list = pd.DataFrame([{
        "Bed":     str(p.get("bed") or "—"),
        "ID":      p["pid"],
        "Overall": round(p["overall_risk"], 3),
        "Sepsis":  round(p["sepsis_score"],  3),
        "Mort":    round(p.get("mortality_score", 0), 3),
        "Level":   p["lv"],
        "4h Δ":    delta_str(p.get("sepsis_delta", 0)),
        "Label":   "POS" if p.get("sepsis_label") else "NEG",
        "h ICU":   int(p.get("hours_in_icu", p.get("seq_len", 0))),
    } for p in fil])

    # Force dark background on the dataframe component
    st.markdown(
        '<style>'
        '[data-testid="stDataFrame"] iframe{background:#0f1117 !important;color-scheme:dark;}'
        '</style>',
        unsafe_allow_html=True,
    )

    evt = st.dataframe(
        df_list,
        use_container_width=True,
        height=min(44 + len(df_list) * 35, 680),
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
        column_config={
            "Bed":     st.column_config.TextColumn("Bed",     width="small"),
            "ID":      st.column_config.TextColumn("ID",      width="small"),
            "Overall": st.column_config.NumberColumn("Overall", format="%.3f", width="small"),
            "Sepsis":  st.column_config.NumberColumn("Sepsis",  format="%.3f", width="small"),
            "Mort":    st.column_config.NumberColumn("Mort",    format="%.3f", width="small"),
            "Level":   st.column_config.TextColumn("Level",   width="small"),
            "4h Δ":    st.column_config.TextColumn("4h Δ",    width="small"),
            "Label":   st.column_config.TextColumn("Label",   width="small"),
            "h ICU":   st.column_config.NumberColumn("h ICU", format="%d",    width="small"),
        },
    )

    # Update session state when a row is clicked
    if hasattr(evt, "selection") and evt.selection.rows:
        clicked_idx = evt.selection.rows[0]
        if 0 <= clicked_idx < len(fil):
            st.session_state["selected_pid"] = fil[clicked_idx]["pid"]

    sel = st.session_state.get("selected_pid") or (fil[0]["pid"] if fil else None)

# ── RIGHT: detail ─────────────────────────────────────────────────────────────
with rcol:
    if not fil:
        st.info("No patients match filters.")
        st.stop()


    p   = next((x for x in fil if x["pid"] == sel), fil[0] if fil else None)
    if p is None:
        st.stop()
    col = lc(p["lv"])

    # Header
    ivs = "  ".join(filter(None, [
        "Antibiotics"  if p.get("on_antibiotics")  else "",
        "Vasopressors" if p.get("on_vasopressors")  else "",
        "Ventilated"   if p.get("on_ventilator")    else "",
        "CRRT"         if p.get("on_crrt")          else "",
    ]))
    st.markdown(
        '<div class="det-hdr">'
        '<div class="det-title">'
        + str(p.get("bed") or "—") + ' &nbsp;&#183;&nbsp; ' + p["pid"]
        + '</div>'
        '<div class="det-meta">Age ' + str(p["age"]) + ' &#183; ' + str(p["sex"])
        + ' &#183; ' + str(p["seq_len"]) + 'h data &#183; Stay ' + str(p["stay_id"])
        + ('&nbsp;&nbsp;&#9670; ' + ivs.replace("  ", " &#9670; ") if ivs else "")
        + '</div></div>',
        unsafe_allow_html=True,
    )

    # Vitals row
    v = p.get("vitals", {})
    vital_items = [
        ("RISK",  str(round(p["overall_risk"],3)), "", p["lv"],  ""),
        ("HR",    str(v.get("hr",   "—")),  vstatus("hr",   v.get("hr",   0)), "", "bpm"),
        ("SBP",   str(v.get("sbp",  "—")),  vstatus("sbp",  v.get("sbp",  0)), "", "mmHg"),
        ("SpO2",  str(v.get("spo2", "—")),  vstatus("spo2", v.get("spo2", 0)), "", "pulse ox"),
        ("TEMP",  str(v.get("temp", "—")),  vstatus("temp", v.get("temp", 0)), "", "degC"),
        ("RR",    str(v.get("rr",   "—")),  vstatus("rr",   v.get("rr",   0)), "", "br/min"),
    ]
    vhtml = '<div class="vrow">'
    for i, (lb, val, st2, sub, un) in enumerate(vital_items):
        if i == 0:
            vhtml += (
                '<div class="vcard" style="border-left:3px solid ' + col + '">'
                '<div class="vlabel">' + lb + '</div>'
                '<div class="vval" style="color:' + col + ';font-size:28px">' + val + '</div>'
                '<div class="vlev" style="color:' + col + '">' + sub + '</div>'
                '</div>'
            )
        else:
            vc = "vval " + st2 if st2 else "vval"
            vhtml += (
                '<div class="vcard">'
                '<div class="vlabel">' + lb + '</div>'
                '<div class="' + vc + '">' + val + '</div>'
                '<div class="vunit">' + un + '</div>'
                '</div>'
            )
    vhtml += '</div>'
    st.markdown(vhtml, unsafe_allow_html=True)

    # Trajectory
    st.markdown('<div class="slabel">RISK TRAJECTORY (live)</div>', unsafe_allow_html=True)
    traj = p.get("sepsis_trajectory", [p["sepsis_score"]] * 24)
    st.plotly_chart(
        traj_fig(traj, p["lv"], t_crit, t_high, t_alert),
        use_container_width=True, config={"displayModeBar": False}
    )


    # Threshold status — uses live thresholds
    st.markdown('<div class="slabel">ALERT THRESHOLD STATUS</div>', unsafe_allow_html=True)
    overall = p["overall_risk"]
    th = ""
    for thresh, lb, tc in [
        (t_crit,  "Critical  >= " + str(round(t_crit,  3)), "#fc8181"),
        (t_high,  "High risk >= " + str(round(t_high,  3)), "#f6ad55"),
        (t_alert, "Alert     >= " + str(round(t_alert, 3)), "#ecc94b"),
    ]:
        exc      = overall >= thresh
        dot_col  = tc if exc else "#22283a"
        stat_col = tc if exc else "#2d3748"
        stat_txt = "EXCEEDED" if exc else "not reached"
        th += (
            '<div class="trow">'
            '<div class="tdot" style="background:' + dot_col + '"></div>'
            '<span class="tname">' + lb + '</span>'
            '<span class="tstat" style="color:' + stat_col + '">' + stat_txt + '</span>'
            '</div>'
        )
    # Weight breakdown
    s_contrib = round(p["sepsis_score"]    * sw, 3)
    m_contrib = round(p.get("mortality_score", p["sepsis_score"]) * mw, 3)
    th += (
        '<div style="padding:10px 0 4px;font-family:IBM Plex Mono,monospace;'
        'font-size:11px;color:#4a5568;border-top:1px solid #1a2235;margin-top:6px">'
        'Overall = Sep(' + str(sep_w) + '%) '
        + str(round(p["sepsis_score"],3)) + ' x ' + str(round(sw,2))
        + ' + Mort(' + str(mort_w) + '%) '
        + str(round(p.get("mortality_score", p["sepsis_score"]),3)) + ' x ' + str(round(mw,2))
        + ' = ' + str(overall)
        + '</div>'
    )
    st.markdown(th, unsafe_allow_html=True)

# ── Footer ─────────────────────────────────────────────────────────────────────
st.markdown(
    '<div style="padding:7px 18px;border-top:1px solid #22283a;margin-top:4px;'
    'font-family:IBM Plex Mono,monospace;font-size:10px;color:#1e2a3a">'
    'Vital Connect · ICU Risk · TFT · MIMIC-IV · AUROC 0.855 · AUPRC 0.740 · '
    'This tool supports clinical decision-making and does not replace clinical judgement.'
    '</div>',
    unsafe_allow_html=True,
)

# ── 3-second live refresh ─────────────────────────────────────────────────────
# Pauses 3 seconds then triggers a full rerun, re-reading synthetic_patients.json
# on every cycle so simulation updates from Cell 5 are reflected automatically.
# Uses st.cache_data.clear() to force fresh file read on each cycle.
time.sleep(3)
st.cache_data.clear()
st.rerun()