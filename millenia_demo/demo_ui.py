"""
Presentation helpers for the Cognitive Health Assessment app.

Everything here is display-only: it formats values, applies the
reference bands used for the colored status labels, and builds the
cohort-comparison charts. No values in the dataset are changed.
"""

import html

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# --------------------------------------------------
# Colors (blue = this patient, gray = cohort)
# --------------------------------------------------

# Millenia brand (matches the presentation deck)
PLUM = "#2A1F49"        # text / dark brand
PLUM_MID = "#4B2E83"    # banner gradient
MAGENTA = "#B31166"     # accent
ORCHID = "#D53DD0"      # outlines / highlights
PATIENT_BLUE = MAGENTA  # highlighted patient in charts
COHORT_GRAY = "#CFC4DD"
INK = PLUM
INK_SECONDARY = "#6B5E80"
FONT_STACK = "'Century Gothic', CenturyGothic, 'Poppins', 'Segoe UI', sans-serif"

# Brain icon: the blue brain from slide 1 of the Millenia deck
import base64 as _b64
from pathlib import Path as _Path

_ASSETS = _Path(__file__).resolve().parent / "assets"
BRAIN_PNG = _ASSETS / "millenia_brain.png"
FAVICON_PNG = _ASSETS / "millenia_favicon.png"
BRAIN_B64 = _b64.b64encode(BRAIN_PNG.read_bytes()).decode() if BRAIN_PNG.is_file() else ""


def brain_tile(size=56, radius=14):
    return (f'<img class="brain-tile" src="data:image/png;base64,{BRAIN_B64}" alt="Millenia" '
            f'style="width:{size}px;height:{size}px;border-radius:{radius}px;">')


# Status tones: (background, text/border, icon)
TONES = {
    "good": ("#E6F6E9", "#0A7A1C", "●"),
    "caution": ("#FFF4D6", "#8A5A00", "▲"),
    "concern": ("#FDE8E8", "#B42323", "◆"),
    "neutral": ("#EEF1F5", "#4A5563", "○"),
}


# --------------------------------------------------
# Global styling
# --------------------------------------------------

def inject_css():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap');

        :root {
            --m-plum: #2A1F49; --m-plum-mid: #4B2E83; --m-magenta: #B31166;
            --m-orchid: #D53DD0; --m-ink2: #6B5E80; --m-line: #E7DDF0;
            --m-font: 'Century Gothic', CenturyGothic, 'Poppins', 'Segoe UI', sans-serif;
        }
        .stApp, .stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3,
        .stApp h4, .stApp button, .stApp input, .stApp textarea,
        .stApp [data-testid="stMarkdownContainer"], .stApp [data-baseweb="select"] div {
            font-family: var(--m-font) !important;
        }
        .stApp h1, .stApp h2, .stApp h3, .stApp h4 {color: var(--m-plum); letter-spacing: -0.01em;}
        .block-container {padding-top: 2rem; padding-bottom: 3rem; max-width: 1250px;}

        .hero {
            position: relative; overflow: hidden;
            background: linear-gradient(115deg, #2A1F49 0%, #3A2766 55%, #4B2E83 100%);
            color: #FFFFFF; border-radius: 18px; padding: 1.5rem 1.9rem;
            margin-bottom: 1.3rem; display: flex; gap: 1.2rem; align-items: center;
        }
        .hero::after {  /* magenta accent block, like the slides */
            content: ""; position: absolute; top: 0; right: 0; width: 120px; height: 14px;
            background: #B31166; border-bottom-left-radius: 10px;
        }
        .hero .brand {font-size: 2.1rem; font-weight: 700; line-height: 1.1; color: #FFFFFF;
                      letter-spacing: 0.01em;}
        .hero .sub {color: #F3C6E4; font-size: 1.02rem; font-weight: 600; margin-top: .15rem;}
        .hero p {color: #DCD3EC; margin: .45rem 0 0 0; font-size: .95rem;}
        .hero .tag {
            display: inline-block; background: rgba(255,255,255,.12);
            border: 1px solid rgba(255,255,255,.3); border-radius: 999px;
            padding: .12rem .65rem; font-size: .75rem; margin-top: .6rem; color: #FFFFFF;
        }
        .brain-tile {flex: 0 0 auto; object-fit: cover; display: block;
                     border: 1px solid rgba(120,190,255,.55);
                     box-shadow: 0 0 0 3px rgba(37,125,224,.18), 0 6px 18px rgba(24,136,221,.45);}

        .card {
            background: #FFFFFF; border: 1px solid var(--m-line); border-radius: 14px;
            padding: 1rem 1.1rem; height: 100%;
            box-shadow: 0 1px 2px rgba(42, 31, 73, .05);
        }
        .card .label {color: var(--m-ink2); font-size: .74rem; text-transform: uppercase;
                      letter-spacing: .07em; margin-bottom: .3rem; font-weight: 600;}
        .card .value {color: var(--m-plum); font-size: 1.7rem; font-weight: 700; line-height: 1.15;}
        .card .unit {color: var(--m-ink2); font-size: .9rem; font-weight: 400;}
        .card .sub {color: var(--m-ink2); font-size: .8rem; margin-top: .4rem;}

        .patient-card {
            background: #FFFFFF; border: 1px solid var(--m-line); border-left: 5px solid #B31166;
            border-radius: 14px; padding: 1.05rem 1.3rem; margin-bottom: 1rem;
            display: flex; gap: 2.4rem; flex-wrap: wrap; align-items: center;
        }
        .patient-card .name {font-size: 1.35rem; font-weight: 700; color: var(--m-plum);}
        .patient-card .pid {color: var(--m-ink2); font-size: .88rem;}
        .patient-card .field .k {color: var(--m-ink2); font-size: .72rem; text-transform: uppercase;
                                 letter-spacing: .07em; font-weight: 600;}
        .patient-card .field .v {color: var(--m-plum); font-size: 1rem; font-weight: 600;}

        .pill {
            display: inline-flex; align-items: center; gap: .35rem;
            border-radius: 999px; padding: .14rem .62rem; font-size: .76rem;
            font-weight: 600; border: 1px solid; white-space: nowrap; line-height: 1.4;
        }

        .indicator-row {
            display: grid; grid-template-columns: 1fr auto; align-items: center; gap: .75rem;
            padding: .6rem 0; border-bottom: 1px solid #F1EAF6;
        }
        .indicator-row:last-child {border-bottom: none;}
        .indicator-row .k {color: var(--m-plum); font-size: .95rem;}
        .indicator-row .v {justify-self: end;}

        .section-title {font-size: 1.05rem; font-weight: 700; color: var(--m-plum);
                        margin: 0 0 .45rem 0; padding-left: .55rem;
                        border-left: 3px solid #D53DD0; line-height: 1.25;}
        .muted {color: var(--m-ink2); font-size: .88rem;}

        .disclaimer {
            background: #FBF4FA; border: 1px solid #EBCFE4; border-radius: 12px;
            padding: .8rem 1rem; color: #5A2F4F; font-size: .85rem; margin-top: 1.5rem;
        }
        @media (max-width: 640px) {
            .hero {flex-direction: column; align-items: flex-start; padding: 1.2rem 1.2rem;}
            .hero .brand {font-size: 1.8rem;}
        }
        [data-testid="stSidebar"] .brand-side {display:flex; gap:.6rem; align-items:center;
            font-weight:700; color:#2A1F49; font-size:1.25rem;}
        </style>
        """,
        unsafe_allow_html=True,
    )


# --------------------------------------------------
# Value helpers
# --------------------------------------------------

def is_missing(value):
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def as_number(value):
    number = pd.to_numeric(pd.Series([value]), errors="coerce").iloc[0]
    return None if pd.isna(number) else float(number)


def display_text(value):
    if is_missing(value):
        return "Unavailable"
    text = str(value).strip()
    # Display-only cleanup of a known typo in the sample dataset
    if text == "No Alcoho Use":
        return "None"
    return text


def fmt_number(number):
    if number is None:
        return "—"
    return f"{number:g}"


def esc(value):
    return html.escape(str(value))


# --------------------------------------------------
# Reference bands for the status labels
# (common screening cut-offs; labels describe a range,
#  they are not a diagnosis)
# --------------------------------------------------

def mmse_band(score):
    if score is None:
        return "neutral", "Not recorded"
    if score >= 24:
        return "good", "Typical range"
    if score >= 18:
        return "caution", "Below typical"
    return "concern", "Well below typical"


def gds_band(score):
    if score is None:
        return "neutral", "Not recorded"
    if score <= 4:
        return "good", "Minimal symptoms"
    if score <= 8:
        return "caution", "Mild symptoms"
    if score <= 11:
        return "concern", "Moderate symptoms"
    return "concern", "Severe symptoms"


def bmi_band(bmi):
    if bmi is None:
        return "neutral", "Not recorded"
    if bmi < 18.5:
        return "caution", "Underweight"
    if bmi < 25:
        return "good", "Healthy range"
    if bmi < 30:
        return "caution", "Overweight"
    return "concern", "Obesity range"


def crp_band(crp):
    if crp is None:
        return "neutral", "Not recorded"
    if crp < 1:
        return "good", "Low"
    if crp <= 3:
        return "caution", "Average"
    return "concern", "Elevated"


# Category tone lookups for the lifestyle / functioning indicators
CATEGORY_TONES = {
    "Sleep_Quality": {"good": "good", "fair": "caution", "poor": "concern"},
    "Physical_Activity": {"high": "good", "good": "good", "moderate": "caution",
                          "fair": "caution", "low": "concern", "poor": "concern"},
    "Social_Engagement": {"high": "good", "moderate": "caution", "low": "concern"},
    "Perceived_Stress": {"low": "good", "moderate": "caution", "high": "concern"},
    "Alcohol_Use": {"no alcoho use": "good", "no alcohol use": "good", "none": "good",
                    "low": "good", "moderate": "caution", "high": "concern"},
    "IADL_Difficulty": {"no difficulty": "good", "mild": "caution",
                        "moderate": "concern", "severe": "concern"},
    "Hypertension": {"no": "good", "yes": "concern"},
    "Subjective_Memory_Concern": {"no": "good", "yes": "caution"},
    "Smoking_Status": {"never": "good", "former": "caution", "current": "concern"},
}


def category_tone(column, value):
    if is_missing(value):
        return "neutral"
    return CATEGORY_TONES.get(column, {}).get(str(value).strip().lower(), "neutral")


# --------------------------------------------------
# HTML building blocks
# --------------------------------------------------

def pill(tone, label):
    background, color, icon = TONES[tone]
    return (
        f'<span class="pill" style="background:{background};color:{color};'
        f'border-color:{color}33;">{icon} {esc(label)}</span>'
    )


def hero():
    st.markdown(
        f"""
        <div class="hero">
            {brain_tile(64, 16)}
            <div>
                <div class="brand">Millenia</div>
                <div class="sub">AI-Assisted Cognitive Risk Assessment</div>
                <p>An interpretable view of cognitive, behavioural, lifestyle and clinical
                indicators, with Millenia explaining the evidence behind every insight.</p>
                <span class="tag">Academic prototype · Synthetic data</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def sidebar_brand():
    st.markdown(f'<div class="brand-side">{brain_tile(34, 9)}<span>Millenia</span></div>',
                unsafe_allow_html=True)


def patient_card(patient, patient_id):
    def get(column):
        return patient[column] if column in patient.index else None

    # De-identified: the card shows the patient ID only, never the name
    title = f"Patient {patient_id}"
    age = as_number(get("Age"))
    education = as_number(get("Education_Years"))

    fields = [
        ("Age", f"{fmt_number(age)} yrs" if age is not None else "Unavailable"),
        ("Occupation", display_text(get("Occupation"))),
        ("Education", f"{fmt_number(education)} yrs" if education is not None else "Unavailable"),
        ("Smoking", display_text(get("Smoking_Status"))),
    ]
    fields_html = "".join(
        f'<div class="field"><div class="k">{esc(k)}</div><div class="v">{esc(v)}</div></div>'
        for k, v in fields
    )

    st.markdown(
        f"""
        <div class="patient-card">
            <div>
                <div class="name">{esc(title)}</div>
                <div class="pid">🔒 De-identified record · names redacted</div>
            </div>
            {fields_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def metric_card(label, value, unit, tone, band_label, sub=""):
    sub_html = f'<div class="sub">{esc(sub)}</div>' if sub else ""
    st.markdown(
        f"""
        <div class="card">
            <div class="label">{esc(label)}</div>
            <div class="value">{esc(value)} <span class="unit">{esc(unit)}</span></div>
            <div style="margin-top:.45rem;">{pill(tone, band_label)}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def indicator_list(patient, items):
    """items: list of (label, column)"""
    rows = []
    for label, column in items:
        value = patient[column] if column in patient.index else None
        tone = category_tone(column, value)
        text = display_text(value)
        rows.append(
            f'<div class="indicator-row"><span class="k">{esc(label)}</span>'
            f'<span class="v">{pill(tone, text)}</span></div>'
        )
    return "".join(rows)


def disclaimer():
    st.markdown(
        """
        <div class="disclaimer">
            <b>Academic prototype.</b> This tool summarizes recorded, synthetic data for
            demonstration. It does not diagnose cognitive impairment or determine an
            individual's clinical risk. Status labels use common screening reference ranges
            for readability only.
        </div>
        """,
        unsafe_allow_html=True,
    )


# --------------------------------------------------
# Cohort comparison chart
# --------------------------------------------------

def cohort_chart(df, column, patient_value, title, axis_title, x_range, marker_name="This patient"):
    """Stacked dot plot: one dot per patient, stacked in neat columns by score."""

    values = pd.to_numeric(df[column], errors="coerce")
    ids = df["Patient_ID"]
    xs, ys, labels, counts = [], [], [], {}
    for pid, v in sorted(zip(ids, values), key=lambda t: (t[1], t[0])):
        if pd.isna(v):
            continue
        k = counts.get(v, 0) + 1
        counts[v] = k
        xs.append(v); ys.append(k); labels.append(pid)
    top = max(counts.values()) if counts else 1

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=xs, y=ys, mode="markers", name="Cohort (1 dot = 1 patient)",
        marker=dict(color=COHORT_GRAY, size=11, line=dict(color="#FFFFFF", width=1.5)),
        customdata=labels,
        hovertemplate="%{customdata}<br>" + axis_title + ": %{x}<extra></extra>",
    ))

    if patient_value is not None:
        y_mark = counts.get(patient_value, 0) + 1.3
        fig.add_shape(type="line", x0=patient_value, x1=patient_value, y0=0.3, y1=y_mark - 0.4,
                      line=dict(color=ORCHID, width=1.5, dash="dot"))
        fig.add_trace(go.Scatter(
            x=[patient_value], y=[y_mark], mode="markers+text", name=marker_name,
            marker=dict(color=MAGENTA, size=16, symbol="diamond",
                        line=dict(color="#FFFFFF", width=2)),
            text=[f"{patient_value:g}"], textposition="top center",
            textfont=dict(color=PLUM, size=13, family=FONT_STACK),
            hovertemplate=marker_name + "<br>" + axis_title + ": %{x}<extra></extra>",
        ))
        top = max(top, y_mark + 1)

    fig.update_layout(
        title=dict(text=title, font=dict(size=15, color=PLUM, family=FONT_STACK), x=0, xanchor="left"),
        height=280,
        margin=dict(l=10, r=10, t=56, b=44),
        paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1,
                    font=dict(color=INK_SECONDARY, size=12, family=FONT_STACK)),
        xaxis=dict(title=dict(text=axis_title, font=dict(color=INK_SECONDARY, size=12)),
                   range=x_range, dtick=5 if x_range[1] > 20 else 3, gridcolor="#F1EAF6",
                   zeroline=False, tickfont=dict(color=INK_SECONDARY), showline=True,
                   linecolor="#E7DDF0"),
        yaxis=dict(visible=False, range=[0, top + 0.8]),
        font=dict(family=FONT_STACK),
        hoverlabel=dict(bgcolor="#FFFFFF", font_color=PLUM, font_family=FONT_STACK),
    )
    return fig


def percentile_text(df, column, value, higher_is_better):
    values = pd.to_numeric(df[column], errors="coerce").dropna()
    if value is None or values.empty:
        return ""
    share_below = (values < value).mean() * 100
    if higher_is_better:
        return f"Higher than {share_below:.0f}% of the cohort"
    share_above = (values > value).mean() * 100
    return f"Lower than {share_above:.0f}% of the cohort"


# --------------------------------------------------
# Live-demo helpers: QR code + access code
# --------------------------------------------------

def qr_png(url, scale=8):
    """Return PNG bytes of a QR code for url (uses the small `segno` library)."""
    import io
    import segno

    buffer = io.BytesIO()
    segno.make(url, error="m").save(buffer, kind="png", scale=scale, border=2,
                                    dark="#2A1F49")
    return buffer.getvalue()


def access_gate(expected_code):
    """Simple access-code screen. Returns True when unlocked."""
    if not expected_code or st.session_state.get("demo_unlocked"):
        return True

    hero()
    left, mid, right = st.columns([1, 1.4, 1])
    with mid:
        with st.container(border=True):
            st.markdown('<div class="section-title">🔒 Enter the demo code</div>',
                        unsafe_allow_html=True)
            st.caption("The presenters will share the code during the session.")
            with st.form("access_form", border=False):
                code = st.text_input("Demo code", type="password",
                                     label_visibility="collapsed",
                                     placeholder="Demo code")
                submitted = st.form_submit_button("Enter", type="primary",
                                                  width="stretch")
            if submitted:
                if code.strip().lower() == str(expected_code).strip().lower():
                    st.session_state["demo_unlocked"] = True
                    st.rerun()
                else:
                    st.error("That code didn't match. Please try again.")
    return False


# --------------------------------------------------
# De-identification: black out the name on handwritten notes
# --------------------------------------------------

import json as _json
from functools import lru_cache as _lru_cache

_REDACT_BOXES = _ASSETS.parent / "redact_boxes.json"


@_lru_cache(maxsize=1)
def _redact_boxes():
    if _REDACT_BOXES.is_file():
        return _json.loads(_REDACT_BOXES.read_text(encoding="utf-8"))
    return {}


def redacted_note_image(path, patient_id):
    """Open a handwritten note and cover the patient's name with a labelled bar.
    The original image file is never changed."""
    from PIL import Image, ImageDraw, ImageFont

    img = Image.open(path).convert("RGB")
    d = ImageDraw.Draw(img)
    for x0, y0, x1, y1 in _redact_boxes().get(str(patient_id).upper(), []):
        d.rectangle([x0, y0, x1, y1], fill=(42, 31, 73))
        try:
            font = ImageFont.truetype("DejaVuSans-Bold.ttf", max(10, int((y1 - y0) * 0.5)))
        except OSError:
            font = ImageFont.load_default()
        if x1 - x0 > (y1 - y0) * 3:
            d.text(((x0 + x1) / 2, (y0 + y1) / 2), "REDACTED", fill=(255, 255, 255),
                   font=font, anchor="mm")
    return img
