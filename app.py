import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st
from pathlib import Path

from data_utils import (
    REQUIRED_COLUMNS,
    load_and_validate_data,
    get_patient_record
)

from visualizations import (
    show_value,
    create_patient_chart
)

from ai_services import (
    generate_insights,
    prepare_patient_evidence,
    generate_followup_response
)

from langchain_core.messages import HumanMessage, AIMessage

# Streamlit page configuration

st.set_page_config(
    page_title="Cognitive Health Assessment",
    page_icon="🧠",
    layout="wide"
)

st.title("Cognitive Health Assessment — Patient Overview")

st.write(
    "Select a patient to view their recorded cognitive, "
    "lifestyle, functional, and physical-health indicators."
)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

def get_patient_file(filename):
    """
    Locate patient files inside the data folder.
    Also supports files kept in the project root.
    """

    data_path = DATA_DIR / filename
    root_path = BASE_DIR / filename

    if data_path.is_file():
        return data_path

    return root_path

uploaded_file = st.file_uploader(
    "Upload patient Excel file",
    type=["xlsx"]
)

if uploaded_file is None:

    st.info("Please upload the patient Excel file to continue.")

    st.stop()

try:
    df = load_and_validate_data(uploaded_file)

except Exception as error:
    st.error(f"Unable to load the Excel file: {error}")
    st.stop()

patient_ids = sorted(df["Patient_ID"].tolist())
selected_patient_id = st.selectbox(
    "Select Patient ID",
    options=["Select a patient ID"] + patient_ids,
    index=0
)

if selected_patient_id == "Select a patient ID":
    st.stop()

previous_patient = st.session_state.get(
    "active_chat_patient"
)

if (
    previous_patient is not None
    and previous_patient != selected_patient_id
):

    st.session_state.pop(
        f"millenia_chat_history_{previous_patient}",
        None
    )

    st.session_state.pop(
        f"millenia_chat_enabled_{previous_patient}",
        None
    )

st.session_state["active_chat_patient"] = selected_patient_id

try:

    patient = get_patient_record(
        df,
        selected_patient_id
    )

except ValueError as error:

    st.error(str(error))

    st.stop()


st.subheader(f"Patient Overview: {selected_patient_id}")

col1, col2 = st.columns(2)

with col1:

    st.metric(
        "Age",
        "Unavailable"
        if pd.isna(patient["Age"])
        else f"{patient['Age']} years"
    )

with col2:

    recorded_indicators = sum(
        not pd.isna(patient[column])
        for column in REQUIRED_COLUMNS
        if column != "Patient_ID"
    )

    st.metric(
        "Recorded indicators",
        f"{recorded_indicators} / {len(REQUIRED_COLUMNS) - 1}"
    )

fig = create_patient_chart(
    patient,
    selected_patient_id
)
st.pyplot(fig, width="stretch")
plt.close(fig)

with st.expander("View recorded patient data"):
    patient_data = patient[REQUIRED_COLUMNS].copy()
    patient_data = patient_data.map(
        lambda value: (
            "Unavailable"
            if pd.isna(value)
            or (
                isinstance(value, str)
                and not value.strip()
            )
            else value
        )
    )
    st.dataframe(
        patient_data.rename("Value").to_frame(),
        width="stretch"
    )

st.caption(
    "This prototype summarizes recorded data. "
    "It does not diagnose cognitive impairment or "
    "determine an individual's clinical risk."
)

patient_suffix = selected_patient_id.lower()
txt_filename = f"sample_unstructured_{patient_suffix}.txt"
txt_path = get_patient_file(txt_filename)
st.subheader("Clinical Source Evidence")
clinical_note = ""

with st.expander(
    "View original clinical note (.txt)",
    expanded=False
):
    if txt_path.is_file():
        try:
            clinical_note = txt_path.read_text(
                encoding="utf-8"
            )
            st.text_area(
                "Original clinical note",
                value=clinical_note,
                height=250,
                disabled=True
            )
        except UnicodeDecodeError:
            st.error(
                "The clinical note could not be decoded as UTF-8."
            )
    else:
        st.info(
            "No .txt clinical note is available for this patient."
        )

st.subheader("Ask Millenia")
st.write(
    "Generate a single cognitive health summary using "
    "the selected patient's structured data and available notes."
)
if st.button(
    "Generate Cognitive Health Insights",
    key=f"insights_{selected_patient_id}"
):
    try:
        with st.spinner(
            "Extracting handwritten text and generating insights..."
        ):
            jpg_filename = f"handwritten_{patient_suffix}.jpg"
            jpg_path = get_patient_file(jpg_filename)
            clean_response, ocr_text = generate_insights(
                patient=patient,
                required_columns=REQUIRED_COLUMNS,
                clinical_note=clinical_note,
                jpg_path=jpg_path
            )
            st.session_state[
                f"insights_result_{selected_patient_id}"
            ] = clean_response

            st.session_state[
                f"insights_ocr_{selected_patient_id}"
            ] = ocr_text

    except Exception as error:

        st.error(
            f"Unable to generate patient insights: {error}"
        )

result_key = f"insights_result_{selected_patient_id}"
if result_key in st.session_state:
    initial_assessment = st.session_state[result_key]
    st.markdown("---")
    st.markdown("### Millenia's Patient Insights")
    st.markdown(initial_assessment)
    st.markdown("---")

    patient_chat_key = (
        f"millenia_chat_history_{selected_patient_id}"
    )
    chat_enabled_key = (
        f"millenia_chat_enabled_{selected_patient_id}"
    )

    if patient_chat_key not in st.session_state:
        st.session_state[patient_chat_key] = []
    if st.button(
        "Want to follow up with Millenia about this patient?",
        key=f"open_chat_{selected_patient_id}"
    ):
        st.session_state[chat_enabled_key] = True

    if st.session_state.get(chat_enabled_key, False):
        st.markdown("### Chat with Millenia")
        st.caption(
            f"Follow-up discussion for patient "
            f"{selected_patient_id}"
        )

        patient_evidence = prepare_patient_evidence(
            patient,
            REQUIRED_COLUMNS
        )

        txt_evidence = (
            clinical_note.strip()
            if clinical_note.strip()
            else "[No original TXT note available.]"
        )

        ocr_evidence = st.session_state.get(
            f"insights_ocr_{selected_patient_id}",
            "[No OCR text available.]"
        )


        # Collect follow-up question
        question = st.chat_input(
            "Ask Millenia a follow-up question...",
            key=f"chat_input_{selected_patient_id}"
        )


        # Generate follow-up response
        if question:
            try:
                with st.spinner("Millenia is responding..."):

                    chat_history = st.session_state[
                        patient_chat_key
                    ]

                    response = generate_followup_response(
                        patient_evidence=patient_evidence,
                        clinical_note=txt_evidence,
                        ocr_text=ocr_evidence,
                        initial_assessment=initial_assessment,
                        chat_history=chat_history,
                        question=question
                    )
                    chat_history.append(
                        HumanMessage(content=question)
                    )

                    chat_history.append(
                        AIMessage(content=response)
                    )

                    st.session_state[
                        patient_chat_key
                    ] = chat_history

            except Exception as error:
                st.error(
                    f"Unable to generate follow-up response: {error}"
                )

        for message in st.session_state[patient_chat_key]:
            if isinstance(message, HumanMessage):
                with st.chat_message("user"):
                    st.markdown(message.content)
            elif isinstance(message, AIMessage):
                with st.chat_message("assistant"):
                    st.markdown(message.content)