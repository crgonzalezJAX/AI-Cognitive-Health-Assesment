"""
Cognitive Health Assessment: Option B live-demo app.

Run from the demo folder:
    cd demo
    streamlit run demo_app.py

This app lives in its own folder and does not modify any of the
original project files. It reuses data_utils.py, prompts.py and the
dataset from the main folder.
"""

import sys
from pathlib import Path

import pandas as pd
import streamlit as st
from langchain_core.messages import AIMessage, HumanMessage

DEMO_DIR = Path(__file__).resolve().parent
ROOT_DIR = DEMO_DIR.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from data_utils import REQUIRED_COLUMNS, get_patient_record, load_and_validate_data  # noqa: E402

import demo_services as ai  # noqa: E402
import demo_ui as ui  # noqa: E402
import streamlit.components.v1 as components  # noqa: E402
from intro import intro_html  # noqa: E402

st.set_page_config(
    page_title="Millenia · Cognitive Risk Assessment",
    page_icon=str(DEMO_DIR / "assets" / "millenia_favicon.png"),
    layout="wide",
    initial_sidebar_state="auto",
)
ui.inject_css()

SAMPLE_DATASET = ROOT_DIR / "cognitive_health_multidomain_50_10-7-26.xlsx"
NOTES_DIR = ROOT_DIR / "clinical_notes"
HANDWRITTEN_DIR = ROOT_DIR / "handwritten_clinical_notes"
THINKING_MSG = "Millenia is thinking… this usually takes 10–30 seconds."


def secret(name, default=None):
    try:
        return st.secrets.get(name, default)
    except Exception:
        return default


# --------------------------------------------------
# Animated intro (once per visit; ?intro=0 in the URL skips it)
# --------------------------------------------------

def _finish_intro():
    st.session_state["intro_done"] = True


if st.query_params.get("intro") == "0":
    st.session_state["intro_done"] = True

if not st.session_state.get("intro_done"):
    st.markdown(
        "<style>[data-testid='stSidebar'],[data-testid='stSidebarCollapsedControl']{display:none}"
        ".block-container{padding-top:1.2rem;max-width:1400px}</style>",
        unsafe_allow_html=True,
    )
    components.html(intro_html(ui.BRAIN_B64), height=560)
    left, _, right = st.columns([1, 3, 1])
    with left:
        st.button("Skip intro", on_click=_finish_intro, width="stretch",
                  icon=":material/fast_forward:")
    with right:
        st.button("Start", on_click=_finish_intro, type="primary", width="stretch",
                  icon=":material/arrow_forward:")
    st.stop()


# --------------------------------------------------
# Access code (only when DEMO_ACCESS_CODE is set in secrets)
# --------------------------------------------------

if not ui.access_gate(secret("DEMO_ACCESS_CODE")):
    st.stop()


# --------------------------------------------------
# Data
# --------------------------------------------------

@st.cache_data(show_spinner=False)
def load_sample():
    return load_and_validate_data(SAMPLE_DATASET)


@st.cache_data(show_spinner=False)
def read_note(patient_id):
    path = NOTES_DIR / f"sample_unstructured_{patient_id.lower()}.txt"
    if path.is_file():
        try:
            return path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            return ""
    return ""


def handwritten_path(patient_id):
    return HANDWRITTEN_DIR / f"handwritten_{patient_id.lower()}.jpg"


def evidence_from(record):
    """Structured values in the same shape the original app sends to the LLM."""
    return {
        column: ("Unavailable" if ui.is_missing(record.get(column)) else str(record.get(column)))
        for column in REQUIRED_COLUMNS
        if column != "Patient_ID"
    }


df = load_sample()
patient_ids = sorted(df["Patient_ID"].tolist())
names = dict(zip(df["Patient_ID"], df["Patient_name"])) if "Patient_name" in df.columns else {}


def patient_label(pid):
    # De-identified: patients are listed by ID only
    return pid


# --------------------------------------------------
# QR code dialog
# --------------------------------------------------

APP_URL = secret("APP_URL")


@st.dialog("📱 Join the live demo", width="large")
def show_qr():
    c1, c2, c3 = st.columns([1, 2, 1])
    with c2:
        st.image(ui.qr_png(APP_URL, scale=14), width="stretch")
    st.markdown(f"<div style='text-align:center;font-size:1.05rem;'>{ui.esc(APP_URL)}</div>",
                unsafe_allow_html=True)
    if secret("DEMO_ACCESS_CODE"):
        st.markdown(
            f"<div style='text-align:center;font-size:1.4rem;margin-top:.6rem;'>"
            f"Demo code: <b>{ui.esc(secret('DEMO_ACCESS_CODE'))}</b></div>",
            unsafe_allow_html=True,
        )


# --------------------------------------------------
# Sidebar
# --------------------------------------------------

with st.sidebar:
    ui.sidebar_brand()
    st.caption("AI-assisted cognitive risk assessment")

    if APP_URL:
        st.divider()
        st.markdown("**📱 Scan to try it**")
        st.image(ui.qr_png(APP_URL, scale=6), width=170)
        if st.button("Show QR full screen", icon=":material/qr_code_2:", width="stretch"):
            show_qr()

    st.divider()
    st.markdown("**Project authors**")
    st.caption("Sriram Murali · Cristobal Gonzalez")
    st.caption("Python · Streamlit · LangChain · OCR · LLM")

ui.hero()

mode = st.segmented_control(
    "Mode",
    ["Explore patients", "Try it yourself"],
    default="Explore patients",
    key="mode",
    label_visibility="collapsed",
) or "Explore patients"

selected_patient_id = None
if mode == "Explore patients":
    selected_patient_id = st.selectbox(
        "Choose a patient ID (60 synthetic, de-identified records)",
        options=patient_ids,
        index=patient_ids.index("P0003") if "P0003" in patient_ids else 0,
        format_func=patient_label,
        key="patient",
    )

if not ai.api_key_configured():
    st.warning(
        "AI is not connected: add `UF_LITELLM_API_KEY` to `.streamlit/secrets.toml` "
        "(locally) or the app's Secrets (Streamlit Cloud). Everything else works.",
        icon=":material/key:",
    )


# --------------------------------------------------
# Shared: Millenia panel (insights + follow-up chat)
# --------------------------------------------------

def millenia_panel(scope, structured, txt_note, ocr_text, sources_text):
    result_key = f"insights_{scope}"
    chat_key = f"chat_{scope}"

    with st.container(border=True):
        top_l, top_r = st.columns([3, 1], vertical_alignment="center")
        with top_l:
            st.markdown('<div class="section-title">Millenia · AI insights</div>',
                        unsafe_allow_html=True)
            st.markdown(f'<div class="muted">{ui.esc(sources_text)}</div>',
                        unsafe_allow_html=True)
        with top_r:
            generate = st.button(
                "Regenerate insights" if result_key in st.session_state else "Generate insights",
                type="primary",
                icon=":material/auto_awesome:",
                width="stretch",
                key=f"btn_{scope}",
                disabled=not ai.api_key_configured(),
            )

    if generate:
        try:
            with st.spinner(THINKING_MSG):
                st.session_state[result_key] = ai.generate_insights(structured, txt_note, ocr_text)
            st.session_state[chat_key] = []
        except Exception as error:
            st.error(f"Millenia couldn't respond just now ({type(error).__name__}). "
                     "Please try again in a moment.")

    if result_key not in st.session_state:
        st.info("Click **Generate insights** to have Millenia assess this profile.",
                icon=":material/lightbulb:")
        return

    assessment = st.session_state[result_key]
    with st.container(border=True):
        st.markdown(assessment)
        st.download_button(
            "Download insights (.md)",
            data=assessment,
            file_name=f"millenia_insights_{scope}.md",
            mime="text/markdown",
            icon=":material/download:",
            key=f"dl_{scope}",
        )

    st.markdown("#### Follow-up with Millenia")
    st.caption("Try: *Why this risk level?* · *What should be checked next?* · "
               "*Which factor matters most?*")
    st.session_state.setdefault(chat_key, [])

    chat_box = st.container()
    question = st.chat_input("Ask Millenia a follow-up question…", key=f"ask_{scope}")
    if question:
        try:
            with st.spinner(THINKING_MSG):
                answer = ai.generate_followup(structured, txt_note, ocr_text, assessment,
                                              st.session_state[chat_key], question)
            st.session_state[chat_key] += [HumanMessage(content=question),
                                           AIMessage(content=answer)]
        except Exception as error:
            st.error(f"Millenia couldn't respond just now ({type(error).__name__}). "
                     "Please try again.")

    with chat_box:
        for message in st.session_state[chat_key]:
            if isinstance(message, HumanMessage):
                with st.chat_message("user"):
                    st.markdown(message.content)
            else:
                with st.chat_message("assistant", avatar="🧠"):
                    st.markdown(message.content)


def metric_row(record, completeness_sub=None):
    mmse = ui.as_number(record.get("MMSE_Score"))
    gds = ui.as_number(record.get("GDS_Score"))
    bmi = ui.as_number(record.get("BMI"))
    crp = ui.as_number(record.get("CRP"))
    recorded = sum(not ui.is_missing(record.get(c)) for c in REQUIRED_COLUMNS if c != "Patient_ID")
    total = len(REQUIRED_COLUMNS) - 1

    m1, m2, m3, m4, m5 = st.columns(5)
    with m1:
        ui.metric_card("MMSE", ui.fmt_number(mmse), "/ 30", *ui.mmse_band(mmse), sub="Cognitive screening")
    with m2:
        ui.metric_card("GDS", ui.fmt_number(gds), "/ 15", *ui.gds_band(gds), sub="Depression screening")
    with m3:
        ui.metric_card("BMI", ui.fmt_number(bmi), "kg/m²", *ui.bmi_band(bmi), sub="Body mass index")
    with m4:
        ui.metric_card("CRP", ui.fmt_number(crp), "mg/L", *ui.crp_band(crp), sub="Inflammation marker")
    with m5:
        ui.metric_card("Data completeness", f"{recorded}/{total}", "",
                       "good" if recorded == total else "caution",
                       completeness_sub or "Indicators", sub="Indicators recorded")
    return mmse, gds


def indicator_panels(record):
    series = pd.Series(record)
    left, right = st.columns(2, gap="medium")
    with left:
        with st.container(border=True):
            st.markdown('<div class="section-title">Lifestyle</div>', unsafe_allow_html=True)
            st.markdown(ui.indicator_list(series, [
                ("Sleep quality", "Sleep_Quality"),
                ("Physical activity", "Physical_Activity"),
                ("Social engagement", "Social_Engagement"),
                ("Perceived stress", "Perceived_Stress"),
                ("Alcohol use", "Alcohol_Use"),
            ]), unsafe_allow_html=True)
    with right:
        with st.container(border=True):
            st.markdown('<div class="section-title">Cognition, function &amp; health</div>',
                        unsafe_allow_html=True)
            items = [
                ("Subjective memory concern", "Subjective_Memory_Concern"),
                ("Daily functioning (IADL difficulty)", "IADL_Difficulty"),
                ("Hypertension", "Hypertension"),
            ]
            if "Smoking_Status" in series.index:
                items.append(("Smoking status", "Smoking_Status"))
            st.markdown(ui.indicator_list(series, items), unsafe_allow_html=True)


def cohort_charts(mmse, gds, marker_name="This patient"):
    st.markdown("#### How this profile compares to the 60-patient cohort")
    st.caption("Each gray dot is one patient; the pink diamond is this profile. Hover for details.")
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        with st.container(border=True):
            st.plotly_chart(ui.cohort_chart(df, "MMSE_Score", mmse, "MMSE score (higher is better)",
                                            "MMSE (0–30)", [0, 31], marker_name),
                            width="stretch", config={"displayModeBar": False})
            st.caption(ui.percentile_text(df, "MMSE_Score", mmse, higher_is_better=True))
    with c2:
        with st.container(border=True):
            st.plotly_chart(ui.cohort_chart(df, "GDS_Score", gds, "GDS score (lower is better)",
                                            "GDS (0–15)", [-0.5, 15.5], marker_name),
                            width="stretch", config={"displayModeBar": False})
            st.caption(ui.percentile_text(df, "GDS_Score", gds, higher_is_better=False))


# ==================================================
# MODE 1: Explore patients
# ==================================================

if mode == "Explore patients":
    pid = selected_patient_id
    patient = get_patient_record(df, pid)
    record = patient.to_dict()
    note = read_note(pid)
    jpg = handwritten_path(pid)
    ocr_text = ai.get_ocr_text(pid)
    n_sources = 1 + int(bool(note.strip())) + int(jpg.is_file())

    ui.patient_card(patient, pid)
    mmse, gds = metric_row(record, f"{n_sources} of 3 sources")
    st.write("")

    view = st.segmented_control(
        "Section",
        ["Overview", "Clinical evidence", "Ask Millenia", "Recorded data"],
        default="Overview",
        key="view",
        label_visibility="collapsed",
    ) or "Overview"
    st.write("")

    if view == "Overview":
        indicator_panels(record)
        cohort_charts(mmse, gds)

    elif view == "Clinical evidence":
        st.caption("The unstructured sources Millenia reads alongside the structured data.")
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            with st.container(border=True):
                st.markdown('<div class="section-title">📄 Clinical note (.txt)</div>',
                            unsafe_allow_html=True)
                if note.strip():
                    with st.container(height=420, border=False):
                        paragraphs = [" ".join(l.strip() for l in block.splitlines())
                                      for block in note.strip().split("\n\n")]
                        st.markdown("\n\n".join(paragraphs))
                else:
                    st.info("No typed clinical note is available for this patient.")
        with c2:
            with st.container(border=True):
                st.markdown('<div class="section-title">✍️ Handwritten note (.jpg)</div>',
                            unsafe_allow_html=True)
                if jpg.is_file():
                    st.image(ui.redacted_note_image(jpg, pid), width="stretch")
                    with st.expander("Text Millenia reads from this note (OCR, name redacted)"):
                        st.text(ocr_text)
                else:
                    st.info("No handwritten note is available for this patient.")

    elif view == "Ask Millenia":
        millenia_panel(
            scope=pid,
            structured=evidence_from(record),
            txt_note=note,
            ocr_text=ocr_text,
            sources_text=(f"Combines structured data, the clinical note and the OCR-read "
                          f"handwritten note ({n_sources} of 3 sources) into one explainable summary."),
        )

    elif view == "Recorded data":
        table = pd.Series({c.replace("_", " "): ui.display_text(record.get(c))
                           for c in REQUIRED_COLUMNS}, name="Value").to_frame()
        table.index.name = "Indicator"
        with st.container(border=True):
            st.markdown('<div class="section-title">Structured record used by Millenia</div>',
                        unsafe_allow_html=True)
            st.dataframe(table, width="stretch", height=530)

# ==================================================
# MODE 2: Try it yourself
# ==================================================

else:
    PRESETS = {
        "Healthy 62-year-old": dict(
            Age=62, MMSE_Score=29, GDS_Score=2, Subjective_Memory_Concern="No",
            Sleep_Quality="Good", Physical_Activity="High", Social_Engagement="High",
            Perceived_Stress="Low", Alcohol_Use="Low", IADL_Difficulty="No Difficulty",
            BMI=23.5, Hypertension="No", CRP=0.8,
            note="Patient reports feeling well. Walks daily and volunteers twice a week. "
                 "No memory complaints from patient or family."),
        "78-year-old, memory concerns": dict(
            Age=78, MMSE_Score=21, GDS_Score=7, Subjective_Memory_Concern="Yes",
            Sleep_Quality="Poor", Physical_Activity="Low", Social_Engagement="Low",
            Perceived_Stress="High", Alcohol_Use="Moderate", IADL_Difficulty="Moderate",
            BMI=31.2, Hypertension="Yes", CRP=5.1,
            note="Son reports she has been missing bills and repeating stories. "
                 "Stopped going to church group. Sleeps poorly and seems low in mood."),
    }
    FIELDS = ["Age", "MMSE_Score", "GDS_Score", "Subjective_Memory_Concern", "Sleep_Quality",
              "Physical_Activity", "Social_Engagement", "Perceived_Stress", "Alcohol_Use",
              "IADL_Difficulty", "BMI", "Hypertension", "CRP", "note"]
    DEFAULTS = dict(Age=70, MMSE_Score=26, GDS_Score=4, Subjective_Memory_Concern="No",
                    Sleep_Quality="Fair", Physical_Activity="Moderate", Social_Engagement="Moderate",
                    Perceived_Stress="Moderate", Alcohol_Use="Low", IADL_Difficulty="No Difficulty",
                    BMI=26.0, Hypertension="No", CRP=2.0, note="")

    for field in FIELDS:
        st.session_state.setdefault(f"f_{field}", DEFAULTS[field])

    def load_preset(name):
        for field, value in PRESETS[name].items():
            st.session_state[f"f_{field}"] = value
        st.session_state.pop("custom_profile", None)

    st.markdown("### Try it yourself")
    st.caption("Build a fictional patient profile, then ask Millenia to assess it. "
               "Please don't enter real personal health information.")

    p1, p2, _ = st.columns([1, 1, 1])
    for col, name in zip((p1, p2), PRESETS):
        with col:
            st.button(f"Example: {name}", on_click=load_preset, args=(name,),
                      width="stretch", icon=":material/person:")

    with st.form("profile_form", border=True):
        st.markdown('<div class="section-title">Cognition &amp; mood</div>', unsafe_allow_html=True)
        a1, a2, a3, a4 = st.columns(4)
        a1.number_input("Age", 40, 100, step=1, key="f_Age")
        a2.slider("MMSE score (0–30)", 0, 30, key="f_MMSE_Score",
                  help="Mini-Mental State Exam. Higher is better; 24+ is the typical range.")
        a3.slider("GDS score (0–15)", 0, 15, key="f_GDS_Score",
                  help="Geriatric Depression Scale. Lower is better; 0–4 is minimal.")
        a4.radio("Memory concern?", ["No", "Yes"], key="f_Subjective_Memory_Concern", horizontal=True)

        st.markdown('<div class="section-title">Lifestyle</div>', unsafe_allow_html=True)
        b1, b2, b3, b4, b5 = st.columns(5)
        b1.selectbox("Sleep quality", ["Good", "Fair", "Poor"], key="f_Sleep_Quality")
        b2.selectbox("Physical activity", ["High", "Moderate", "Low"], key="f_Physical_Activity")
        b3.selectbox("Social engagement", ["High", "Moderate", "Low"], key="f_Social_Engagement")
        b4.selectbox("Perceived stress", ["Low", "Moderate", "High"], key="f_Perceived_Stress")
        b5.selectbox("Alcohol use", ["None", "Low", "Moderate", "High"], key="f_Alcohol_Use")

        st.markdown('<div class="section-title">Function &amp; physical health</div>',
                    unsafe_allow_html=True)
        c1, c2, c3, c4 = st.columns(4)
        c1.selectbox("IADL difficulty", ["No Difficulty", "Mild", "Moderate", "Severe"],
                     key="f_IADL_Difficulty", help="Difficulty with everyday tasks like bills or medications.")
        c2.number_input("BMI (kg/m²)", 12.0, 60.0, step=0.1, key="f_BMI")
        c3.radio("Hypertension?", ["No", "Yes"], key="f_Hypertension", horizontal=True)
        c4.number_input("CRP (mg/L)", 0.0, 50.0, step=0.1, key="f_CRP")

        st.text_area("Clinical note (optional)", key="f_note", height=110,
                     placeholder="e.g. Daughter reports he forgets appointments and has stopped "
                                 "going to his weekly card group…")

        submitted = st.form_submit_button("Build profile", type="primary",
                                          icon=":material/check_circle:")

    if submitted:
        profile = {field: st.session_state[f"f_{field}"] for field in FIELDS if field != "note"}
        profile["Patient_ID"] = "CUSTOM"
        signature = tuple(sorted({**profile, "note": st.session_state["f_note"]}.items()))
        if st.session_state.get("custom_signature") != signature:
            st.session_state.pop("insights_custom", None)
            st.session_state.pop("chat_custom", None)
        st.session_state["custom_signature"] = signature
        st.session_state["custom_profile"] = profile
        st.session_state["custom_note"] = st.session_state["f_note"]

    profile = st.session_state.get("custom_profile")
    if profile is None:
        st.info("Fill in the form (or load an example) and click **Build profile**.",
                icon=":material/edit_note:")
    else:
        st.write("")
        mmse, gds = metric_row(profile, "Your profile")
        st.write("")
        indicator_panels(profile)
        cohort_charts(mmse, gds, "Your profile")
        st.write("")
        millenia_panel(
            scope="custom",
            structured=evidence_from(profile),
            txt_note=st.session_state.get("custom_note", ""),
            ocr_text="[No handwritten note provided for this profile.]",
            sources_text="Uses the values you entered plus your clinical note, if any.",
        )

ui.disclaimer()
