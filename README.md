# AI Cognitive Health Assessment

### An LLM-Based AI-Assisted Cognitive Health Assessment Prototype

**Project Authors & Co-Developers**

- **Sriram Murali** - [@dev-sriram](https://github.com/dev-sriram)
- **Cristobal Gonzalez** - [@crgonzalezJAX](https://github.com/crgonzalezJAX)

## About the Project

An LLM-based prototype exploring cognitive health assessment through structured clinical indicators and unstructured patient information, generating AI-assisted insights with supporting evidence.

## Technical Approach

- Large Language Model (LLM)-based analysis using LangChain.
- Integration of structured and unstructured patient information.
- AI-generated interpretations of cognitive, behavioural, functional and lifestyle indicators.
- Evidence-informed outputs to support transparent interpretation.

## Dataset & Data Sources

The project uses a manually curated and modified synthetic dataset created for prototype development and demonstration.

Three complementary data sources are used:

1. **Excel (.xlsx):** Structured patient-level information, including cognitive scores, behavioural indicators, lifestyle factors and clinical variables.
2. **Text (.txt):** Synthetic unstructured clinical notes containing additional patient context.
3. **Images (.jpg):** Synthetic handwritten clinical notes intended for OCR-based text extraction.

All patient records and associated files are synthetic and do not represent real individuals.

## Implementation & Missing-Data Handling

The application supports flexible patient-level data availability across the three sources:

- Excel data serves as the primary structured data source.
- If a patient's JPG image is unavailable, the application can proceed using the available Excel and TXT information.
- If both JPG and TXT files are unavailable, the application can still operate using Excel data alone.
- The application handles missing supplementary files without requiring all three sources to be present.

This allows the prototype to demonstrate AI-assisted analysis under different data-availability scenarios.

## Technologies Used

Python · Streamlit · LangChain · OCR · LLM

## Project Contributions

Jointly conceptualized, developed, and evaluated by both project authors.

## Disclaimer

This is an academic prototype and is not intended for clinical diagnosis or medical decision-making.
