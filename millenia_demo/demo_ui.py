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

PATIENT_BLUE = "#257DE0"
COHORT_GRAY = "#B8C2CE"
INK = "#191919"
INK_SECONDARY = "#5F6B7A"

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
        .block-container {padding-top: 2rem; padding-bottom: 3rem; max-width: 1250px;}
        h1, h2, h3 {letter-spacing: -0.01em;}

        .hero {
            background: linear-gradient(120deg, #0F4A96 0%, #1B64BE 55%, #2D82D8 100%);
            color: #FFFFFF; border-radius: 16px; padding: 1.6rem 1.9rem;
            margin-bottom: 1.4rem;
        }
        .hero h1 {color: #FFFFFF; font-size: 1.9rem; margin: 0 0 .35rem 0; padding: 0;}
        .hero p {color: #DCE9FA; margin: 0; font-size: 1rem;}
        .hero .tag {
            display: inline-block; background: rgba(255,255,255,.16);
            border: 1px solid rgba(255,255,255,.35); border-radius: 999px;
            padding: .15rem .7rem; font-size: .78rem; margin-bottom: .7rem;
        }

        .card {
            background: #FFFFFF; border: 1px solid #E1E7EF; border-radius: 14px;
            padding: 1rem 1.15rem; height: 100%;
            box-shadow: 0 1px 2px rgba(16, 24, 40, .04);
        }
        .card .label {color: #5F6B7A; font-size: .8rem; text-transform: uppercase;
                      letter-spacing: .05em; margin-bottom: .25rem;}
        .card .value {color: #191919; font-size: 1.65rem; font-weight: 650; line-height: 1.2;}
        .card .unit {color: #5F6B7A; font-size: .9rem; font-weight: 400;}
        .card .sub {color: #5F6B7A; font-size: .8rem; margin-top: .35rem;}

        .patient-card {
            background: #FFFFFF; border: 1px solid #E1E7EF; border-radius: 14px;
            padding: 1.1rem 1.3rem; margin-bottom: 1rem;
            display: flex; gap: 2.2rem; flex-wrap: wrap; align-items: center;
        }
        .patient-card .name {font-size: 1.35rem; font-weight: 650; color: #191919;}
        .patient-card .pid {color: #5F6B7A; font-size: .9rem;}
        .patient-card .field .k {color: #5F6B7A; font-size: .75rem; text-transform: uppercase;
                                 letter-spacing: .05em;}
        .patient-card .field .v {color: #191919; font-size: 1rem; font-weight: 550;}

        .pill {
            display: inline-flex; align-items: center; gap: .35rem;
            border-radius: 999px; padding: .12rem .6rem; font-size: .78rem;
            font-weight: 600; border: 1px solid; white-space: nowrap;
        }

        .indicator-row {
            display: flex; justify-content: space-between; align-items: center;
            padding: .55rem 0; border-bottom: 1px solid #EEF1F5;
        }
        .indicator-row:last-child {border-bottom: none;}
        .indicator-row .k {color: #3A4554; font-size: .95rem;}
        .indicator-row .v {display: flex; gap: .6rem; align-items: center;
                           font-weight: 600; color: #191919;}

        .section-title {font-size: 1.05rem; font-weight: 650; color: #191919;
                        margin: 0 0 .4rem 0;}
        .muted {color: #5F6B7A; font-size: .88rem;}

        .disclaimer {
            background: #FFF8E6; border: 1px solid #F3DFA8; border-radius: 12px;
            padding: .8rem 1rem; color: #5C4A12; font-size: .85rem; margin-top: 1.5rem;
        }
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
        """
        <div class="hero">
            <span class="tag">Academic prototype · Synthetic data</span>
            <h1>🧠 Cognitive Health Assessment</h1>
            <p>An interpretable, LLM-assisted view of cognitive, behavioural, lifestyle,
            and clinical indicators, with Millenia, our AI assistant, explaining the evidence.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def patient_card(patient, patient_id):
    def get(column):
        return patient[column] if column in patient.index else None

    name = display_text(get("Patient_name"))
    title = name if name != "Unavailable" else patient_id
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
                <div class="pid">Patient ID · {esc(patient_id)}</div>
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
    """Dot strip of every patient in the cohort with this patient highlighted."""

    values = pd.to_numeric(df[column], errors="coerce").dropna()
    ids = df.loc[values.index, "Patient_ID"]

    fig = go.Figure()

    fig.add_trace(
        go.Box(
            x=values,
            y=["Cohort"] * len(values),
            name="Cohort",
            orientation="h",
            boxpoints="all",
            jitter=0.55,
            pointpos=0,
            marker=dict(color=COHORT_GRAY, size=8, opacity=0.85,
                        line=dict(color="#FFFFFF", width=1)),
            line=dict(color="#8C99A8", width=1.5),
            fillcolor="rgba(184,194,206,0.18)",
            customdata=ids,
            hovertemplate="%{customdata}<br>" + axis_title + ": %{x}<extra></extra>",
            showlegend=True,
        )
    )

    if patient_value is not None:
        fig.add_trace(
            go.Scatter(
                x=[patient_value],
                y=["Cohort"],
                mode="markers+text",
                name=marker_name,
                marker=dict(color=PATIENT_BLUE, size=16, symbol="diamond",
                            line=dict(color="#FFFFFF", width=2)),
                text=[f"{patient_value:g}"],
                textposition="top center",
                textfont=dict(color=INK, size=13),
                hovertemplate=marker_name + "<br>" + axis_title + ": %{x}<extra></extra>",
            )
        )

    fig.update_layout(
        title=dict(text=title, font=dict(size=15, color=INK), x=0, xanchor="left"),
        height=230,
        margin=dict(l=10, r=10, t=50, b=40),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1,
                    font=dict(color=INK_SECONDARY, size=12)),
        xaxis=dict(title=dict(text=axis_title, font=dict(color=INK_SECONDARY, size=12)),
                   range=x_range, gridcolor="#EEF1F5", zeroline=False,
                   tickfont=dict(color=INK_SECONDARY)),
        yaxis=dict(showticklabels=False, showgrid=False),
        font=dict(family="sans-serif"),
        hoverlabel=dict(bgcolor="#FFFFFF", font_color=INK),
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
                                    dark="#0F4A96")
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
