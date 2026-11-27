import pandas as pd
import matplotlib.pyplot as plt

def show_value(value, suffix=""):
    """Return a readable value, including missing values."""

    if pd.isna(value):
        return "Unavailable"

    if isinstance(value, str) and not value.strip():
        return "Unavailable"

    return f"{value}{suffix}"


def numeric_value(patient, column):
    """Convert a patient measurement to a number if possible."""

    return pd.to_numeric(
        pd.Series([patient[column]]),
        errors="coerce"
    ).iloc[0]

def create_patient_chart(patient, selected_patient_id):

    fig, axes = plt.subplots(2, 2, figsize=(13, 8))
    ax1, ax2, ax3, ax4 = axes.flatten()

    fig.suptitle(
        f"Patient Overview — {selected_patient_id}",
        fontsize=16,
        fontweight="bold"
    )

    ax1.set_title("A. Cognitive and Mood")

    score_info = [
        ("MMSE", "MMSE_Score", 30),
        ("GDS", "GDS_Score", 15)
    ]

    for y, (label, column, maximum) in enumerate(score_info):

        value = numeric_value(patient, column)

        # Background bar indicates the scale
        ax1.barh(
            y,
            maximum,
            color="lightgrey",
            height=0.48
        )

        if pd.notna(value):

            ax1.barh(
                y,
                value,
                color="steelblue",
                height=0.48
            )

            ax1.text(
                min(value + maximum * 0.02, maximum * 0.83),
                y,
                f"{value:g}/{maximum}",
                va="center"
            )

        else:

            ax1.text(
                maximum * 0.5,
                y,
                "Unavailable",
                ha="center",
                va="center"
            )

    ax1.set_yticks([0, 1], ["MMSE", "GDS"])
    ax1.invert_yaxis()
    ax1.set_xlim(0, 34)
    ax1.set_xlabel("Recorded score (different scales)")

    ax1.text(
        0,
        -0.28,
        "Memory concern: "
        + show_value(patient["Subjective_Memory_Concern"]),
        transform=ax1.transAxes,
        fontsize=9
    )

    ax1.grid(axis="x", alpha=0.2)
    ax1.set_axisbelow(True)

    # --------------------------------------------------
    # B. Lifestyle indicators
    # --------------------------------------------------

    ax2.set_title("B. Lifestyle Indicators")
    ax2.axis("off")

    lifestyle = [
        ("Sleep quality", "Sleep_Quality"),
        ("Physical activity", "Physical_Activity"),
        ("Social engagement", "Social_Engagement"),
        ("Perceived stress", "Perceived_Stress"),
        ("Alcohol Use", "Alcohol_Use")
    ]

    for i, (label, column) in enumerate(lifestyle):

        y_position = 0.85 - i * 0.22

        ax2.text(
            0.02,
            y_position,
            label,
            transform=ax2.transAxes,
            fontsize=10
        )

        ax2.text(
            0.98,
            y_position,
            show_value(patient[column]),
            transform=ax2.transAxes,
            fontsize=10,
            ha="right",
            fontweight="bold"
        )

    ax3.set_title("C. Daily Functioning")
    ax3.axis("off")

    ax3.text(
        0.5,
        0.68,
        "IADL difficulty",
        transform=ax3.transAxes,
        ha="center",
        fontsize=12
    )

    ax3.text(
        0.5,
        0.40,
        show_value(patient["IADL_Difficulty"]),
        transform=ax3.transAxes,
        ha="center",
        fontsize=16,
        fontweight="bold"
    )

    ax3.text(
        0.5,
        0.15,
        "Recorded category; not a diagnosis",
        transform=ax3.transAxes,
        ha="center",
        fontsize=9
    )

    ax4.set_title("D. Physical Health")
    ax4.axis("off")

    health = [
        ("BMI", "BMI", " kg/m²"),
        ("Hypertension", "Hypertension", ""),
        ("CRP", "CRP", " mg/L")
    ]

    for i, (label, column, suffix) in enumerate(health):

        value = patient[column]

        if label in ["BMI", "CRP"]:

            number = numeric_value(patient, column)

            display_value = (
                f"{number:g}{suffix}"
                if pd.notna(number)
                else "Unavailable"
            )

        else:
            display_value = show_value(value)

        y_position = 0.78 - i * 0.29

        ax4.text(
            0.02,
            y_position,
            label,
            transform=ax4.transAxes,
            fontsize=10
        )

        ax4.text(
            0.98,
            y_position,
            display_value,
            transform=ax4.transAxes,
            fontsize=11,
            ha="right",
            fontweight="bold"
        )

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    return fig