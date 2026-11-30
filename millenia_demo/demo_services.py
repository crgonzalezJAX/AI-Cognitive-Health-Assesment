"""
AI services for the Option B demo.

Reuses the project's prompts (prompts.py) unchanged. Differences from
ai_services.py:
  * model / base_url come from secrets, with UF NaviGator defaults
  * handwritten-note text is read from a pre-computed OCR cache
    (ocr_cache.json), so the hosted demo does not need PyTorch/easyocr
  * works with any dict of patient values, so it also powers the
    "Try it yourself" form
"""

import json
import re
import sys
from pathlib import Path

import streamlit as st
from langchain_openai import ChatOpenAI

DEMO_DIR = Path(__file__).resolve().parent
ROOT_DIR = DEMO_DIR.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from prompts import cognitive_prompt, followup_prompt  # noqa: E402

DEFAULT_MODEL = "gpt-oss-20b"
DEFAULT_BASE_URL = "https://api.ai.it.ufl.edu/v1"
OCR_CACHE_PATH = DEMO_DIR / "ocr_cache.json"


def _secret(name, default=None):
    try:
        return st.secrets.get(name, default)
    except Exception:
        return default


def api_key_configured():
    return bool(_secret("UF_LITELLM_API_KEY"))


@st.cache_resource
def load_llm():
    return ChatOpenAI(
        model=_secret("MODEL", DEFAULT_MODEL),
        api_key=_secret("UF_LITELLM_API_KEY"),
        base_url=_secret("BASE_URL", DEFAULT_BASE_URL),
        temperature=0,
        timeout=90,
        max_retries=1,
    )


@st.cache_data
def load_ocr_cache():
    if OCR_CACHE_PATH.is_file():
        return json.loads(OCR_CACHE_PATH.read_text(encoding="utf-8"))
    return {}


def get_ocr_text(patient_id):
    text = load_ocr_cache().get(str(patient_id).upper())
    return text if text else "[No handwritten JPG note available.]"


REFERENCE_RANGES = (
    "Use these common screening reference ranges when describing scores "
    "(they describe ranges, not diagnoses): "
    "MMSE (0-30): 24-30 typical range, 18-23 below typical, under 18 well below typical. "
    "GDS-15 (0-15): 0-4 minimal, 5-8 mild, 9-11 moderate, 12-15 severe depressive symptoms. "
    "BMI: under 18.5 underweight, 18.5-24.9 healthy, 25-29.9 overweight, 30+ obesity range. "
    "CRP (mg/L): under 1 low, 1-3 average, over 3 elevated."
)


def _with_reference(structured_data):
    return {**structured_data, "Reference_Ranges": REFERENCE_RANGES}


def _clean(text):
    return re.sub(r"<br\s*/?>", "\n", text or "", flags=re.IGNORECASE).strip()


def generate_insights(structured_data, txt_note, ocr_text):
    prompt_text = cognitive_prompt.format(
        structured_data=json.dumps(_with_reference(structured_data), indent=2),
        txt_note=txt_note.strip() if txt_note and txt_note.strip() else "[No TXT note available.]",
        ocr_text=ocr_text,
    )
    response = load_llm().invoke(prompt_text)
    return _clean(response.content)


def generate_followup(structured_data, txt_note, ocr_text,
                      initial_assessment, chat_history, question):
    chain = followup_prompt | load_llm()
    response = chain.invoke({
        "patient_evidence": json.dumps(_with_reference(structured_data), indent=2),
        "txt_note": txt_note.strip() if txt_note and txt_note.strip()
        else "[No original TXT note available.]",
        "ocr_text": ocr_text,
        "initial_assessment": initial_assessment,
        "chat_history": chat_history,
        "question": question,
    })
    return _clean(response.content)
