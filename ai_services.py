import re
import json
import easyocr
import streamlit as st
from pathlib import Path
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage
from prompts import cognitive_prompt, followup_prompt

@st.cache_resource
def load_ocr_reader():

    return easyocr.Reader(
        ["en"],
        gpu=False
    )


@st.cache_resource
def load_llm():

    return ChatOpenAI(
        model="",
        api_key=st.secrets["UF_LITELLM_API_KEY"],
        base_url="",
        temperature=0
    )

def extract_handwritten_text(jpg_path):

    jpg_path = Path(jpg_path)

    if not jpg_path.is_file():

        return "[No handwritten JPG note available.]"

    reader = load_ocr_reader()

    extracted_lines = reader.readtext(
        str(jpg_path),
        detail=0,
        paragraph=True
    )

    ocr_text = "\n".join(extracted_lines).strip()

    if not ocr_text:

        return "[No readable text detected by OCR.]"

    return ocr_text

def prepare_patient_evidence(patient, required_columns):

    return {
        column: (
            "Unavailable"
            if pd_is_missing(patient[column])
            else str(patient[column])
        )
        for column in required_columns
        if column != "Patient_ID"
    }


def pd_is_missing(value):
    """Check whether a patient value is missing."""

    import pandas as pd

    return pd.isna(value)


def generate_insights(
    patient,
    required_columns,
    clinical_note,
    jpg_path
):

    ocr_text = extract_handwritten_text(jpg_path)

    structured_data = prepare_patient_evidence(
        patient,
        required_columns
    )

    prompt_text = cognitive_prompt.format(
        structured_data=json.dumps(
            structured_data,
            indent=2
        ),
        txt_note=(
            clinical_note
            if clinical_note.strip()
            else "[No TXT note available.]"
        ),
        ocr_text=ocr_text
    )
    llm = load_llm()

    response = llm.invoke(prompt_text)
    clean_response = re.sub(
        r"<br\s*/?>",
        "\n",
        response.content,
        flags=re.IGNORECASE
    )

    return clean_response, ocr_text

def generate_followup_response(
    patient_evidence,
    clinical_note,
    ocr_text,
    initial_assessment,
    chat_history,
    question
):

    llm = load_llm()

    # Create follow-up LLM chain
    followup_chain = followup_prompt | llm

    # Generate response
    response = followup_chain.invoke({

        "patient_evidence": json.dumps(
            patient_evidence,
            indent=2
        ),

        "txt_note": (
            clinical_note.strip()
            if clinical_note.strip()
            else "[No original TXT note available.]"
        ),

        "ocr_text": ocr_text,

        "initial_assessment": initial_assessment,

        "chat_history": chat_history,

        "question": question
    })
    clean_response = re.sub(
        r"<br\s*/?>",
        "\n",
        response.content,
        flags=re.IGNORECASE
    )
    return clean_response