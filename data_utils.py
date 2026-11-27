import pandas as pd

REQUIRED_COLUMNS = [
    "Patient_ID",
    "Age",
    "MMSE_Score",
    "GDS_Score",
    "Subjective_Memory_Concern",
    "Sleep_Quality",
    "Physical_Activity",
    "Social_Engagement",
    "Perceived_Stress",
    "Alcohol_Use",
    "IADL_Difficulty",
    "BMI",
    "Hypertension",
    "CRP"
]

def load_and_validate_data(uploaded_file):
    df = pd.read_excel(uploaded_file)

    missing_columns = [
        column
        for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            "The dataset is missing these required columns: "
            + ", ".join(missing_columns)
        )

    df["Patient_ID"] = (
        df["Patient_ID"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    df = df.dropna(subset=["Patient_ID"])
    df = df[
        df["Patient_ID"].str.len() > 0
    ]

    if df["Patient_ID"].duplicated().any():

        duplicates = df.loc[
            df["Patient_ID"].duplicated(keep=False),
            "Patient_ID"
        ].unique()

        raise ValueError(
            "Duplicate patient IDs were found: "
            + ", ".join(duplicates)
            + ". Resolve these before using the application."
        )

    # Step 6: Check for an empty dataset
    if df.empty:
        raise ValueError(
            "No valid patient records were found."
        )

    return df

def get_patient_record(df, selected_patient_id):

    match = df.loc[
        df["Patient_ID"] == selected_patient_id
    ]

    if len(match) != 1:
        raise ValueError(
            "Exactly one patient record was expected."
        )

    return match.iloc[0]
