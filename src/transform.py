"""
transform.py
------------
Étape 2 du pipeline ETL : nettoyage, normalisation et feature engineering.
"""

import pandas as pd
import numpy as np
import logging
import re

logger = logging.getLogger(__name__)


# ─── Colonnes utiles à conserver ───────────────────────────────────────────────
KEEP_COLS = [
    "job_id",
    "title",
    "company_name",
    "location",
    "description",
    "max_salary",
    "min_salary",
    "pay_period",
    "formatted_experience_level",
    "formatted_work_type",
    "remote_allowed",
    "listed_time",
    "applies",
    "views",
    "skills_desc",
]

# ─── Normalisation des salaires ────────────────────────────────────────────────
PERIOD_TO_ANNUAL = {
    "HOURLY": 1820,  # 35h/semaine × 52 semaines
    "MONTHLY": 12,
    "YEARLY": 1,
    "WEEKLY": 52,
    "DAILY": 260,
}

# ─── Mots-clés data ─────────────────────────────────────────────────────────────
DATA_ROLE_PATTERNS = {
    "Data Engineer": r"data engineer|data pipeline|etl|dbt|spark|airflow",
    "Data Scientist": r"data scientist|machine learning|deep learning|nlp|llm",
    "Data Analyst": r"data analyst|business analyst|bi analyst|reporting",
    "ML Engineer": r"ml engineer|mlops|model deployment|feature store",
    "Analytics Engineer": r"analytics engineer|dbt|data modeling",
    "BI Developer": r"bi developer|power bi|tableau|looker|qlik",
    "Data Manager": r"data manager|data governance|data steward",
    "Other": r".*",
}

# ─── Compétences à détecter ─────────────────────────────────────────────────────
SKILLS = [
    "python",
    "sql",
    "spark",
    "scala",
    "java",
    "r",
    "airflow",
    "dbt",
    "kafka",
    "kubernetes",
    "docker",
    "aws",
    "gcp",
    "azure",
    "pandas",
    "numpy",
    "scikit-learn",
    "tensorflow",
    "pytorch",
    "tableau",
    "power bi",
    "looker",
    "plotly",
    "dax",
    "postgresql",
    "mysql",
    "bigquery",
    "snowflake",
    "redshift",
    "databricks",
]


def clean_postings(df: pd.DataFrame) -> pd.DataFrame:
    """Nettoyage principal du DataFrame des offres."""
    logger.info("Nettoyage des offres d'emploi...")

    # Garder seulement les colonnes disponibles
    cols = [c for c in KEEP_COLS if c in df.columns]
    df = df[cols].copy()

    # Dédoublonnage
    before = len(df)
    df = df.drop_duplicates(subset=["job_id"] if "job_id" in df.columns else None)
    logger.info(f"Doublons supprimés : {before - len(df)}")

    # Dates
    if "listed_time" in df.columns:
        df["listed_time"] = pd.to_datetime(
            df["listed_time"], unit="ms", errors="coerce"
        )
        df["year"] = df["listed_time"].dt.year
        df["month"] = df["listed_time"].dt.month
        df["week"] = df["listed_time"].dt.isocalendar().week.astype("Int64")

    # Salaires normalisés en annuel
    df = _normalize_salary(df)

    # Localisation
    df = _parse_location(df)

    # Catégorie de rôle data
    df["data_role"] = df["title"].apply(_classify_role)

    # Niveau d'expérience simplifié
    exp_map = {
        "Entry level": "Junior",
        "Associate": "Junior",
        "Mid-Senior level": "Senior",
        "Director": "Lead/Director",
        "Executive": "Lead/Director",
        "Internship": "Internship",
        "Not Applicable": "N/A",
    }
    if "formatted_experience_level" in df.columns:
        df["experience_level"] = (
            df["formatted_experience_level"].map(exp_map).fillna("N/A")
        )

    # Remote flag
    if "remote_allowed" in df.columns:
        df["is_remote"] = df["remote_allowed"].fillna(0).astype(bool)

    # Type de contrat simplifié
    if "formatted_work_type" in df.columns:
        df["work_type"] = df["formatted_work_type"].fillna("Unknown")

    logger.info(f"Nettoyage terminé : {len(df):,} offres conservées")
    return df


def extract_skills(df: pd.DataFrame, text_col: str = "description") -> pd.DataFrame:
    """
    Crée une colonne booléenne par compétence détectée dans la description.
    Retourne un DataFrame avec job_id + colonnes skill_*.
    """
    logger.info("Extraction des compétences...")

    if text_col not in df.columns:
        logger.warning(f"Colonne '{text_col}' absente, extraction ignorée.")
        return pd.DataFrame()

    ref_col = "job_id" if "job_id" in df.columns else df.columns[0]
    skills_df = df[[ref_col]].copy()

    text = df[text_col].fillna("").str.lower()
    for skill in SKILLS:
        pattern = skill.replace("+", r"\+").replace(".", r"\.")
        skills_df[f"skill_{skill.replace(' ', '_').replace('-', '_')}"] = (
            text.str.contains(pattern, regex=True)
        )

    return skills_df


def aggregate_skills(skills_df: pd.DataFrame) -> pd.DataFrame:
    """Compte les occurrences de chaque compétence."""
    skill_cols = [c for c in skills_df.columns if c.startswith("skill_")]
    counts = skills_df[skill_cols].sum().reset_index()
    counts.columns = ["skill", "count"]
    counts["skill"] = counts["skill"].str.replace("skill_", "", regex=False)
    return counts.sort_values("count", ascending=False)


# ─── Helpers privés ─────────────────────────────────────────────────────────────


def _normalize_salary(df: pd.DataFrame) -> pd.DataFrame:
    """Convertit min/max salary en équivalent annuel (USD)."""
    if "min_salary" not in df.columns or "max_salary" not in df.columns:
        return df

    df["min_salary"] = pd.to_numeric(df["min_salary"], errors="coerce")
    df["max_salary"] = pd.to_numeric(df["max_salary"], errors="coerce")

    multiplier = (
        df["pay_period"].map(PERIOD_TO_ANNUAL).fillna(1)
        if "pay_period" in df.columns
        else 1
    )

    df["annual_min_salary"] = df["min_salary"] * multiplier
    df["annual_max_salary"] = df["max_salary"] * multiplier
    df["annual_avg_salary"] = (df["annual_min_salary"] + df["annual_max_salary"]) / 2

    # Filtre aberrations (< 10k$ ou > 500k$ annuel)
    mask = (df["annual_avg_salary"] < 10_000) | (df["annual_avg_salary"] > 500_000)
    df.loc[mask, ["annual_min_salary", "annual_max_salary", "annual_avg_salary"]] = (
        np.nan
    )

    return df


def _parse_location(df: pd.DataFrame) -> pd.DataFrame:
    """Extrait ville et état depuis la colonne location."""
    if "location" not in df.columns:
        return df

    split = df["location"].str.split(",", expand=True)
    df["city"] = split[0].str.strip() if 0 in split.columns else np.nan
    df["state"] = split[1].str.strip() if 1 in split.columns else np.nan
    return df


def _classify_role(title: str) -> str:
    """Classifie un intitulé de poste dans une catégorie data."""
    if pd.isna(title):
        return "Other"
    title_lower = str(title).lower()
    for role, pattern in DATA_ROLE_PATTERNS.items():
        if re.search(pattern, title_lower):
            return role
    return "Other"


if __name__ == "__main__":
    from extract import load_postings

    df_raw = load_postings()
    df_clean = clean_postings(df_raw)
    skills_df = extract_skills(df_clean)
    print(df_clean.dtypes)
    print(df_clean["data_role"].value_counts())
