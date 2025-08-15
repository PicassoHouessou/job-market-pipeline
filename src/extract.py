"""
extract.py
----------
Étape 1 du pipeline ETL : chargement des données brutes.
Source : LinkedIn Job Postings dataset (Kaggle)
        https://www.kaggle.com/datasets/arshkon/linkedin-job-postings
"""

import pandas as pd
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

RAW_DIR = Path(__file__).parent.parent / "data" / "raw"
PROCESSED_DIR = Path(__file__).parent.parent / "data" / "processed"


def load_postings(filepath: str | Path = None) -> pd.DataFrame:
    """
    Charge le fichier CSV principal des offres d'emploi.
    Si aucun fichier n'est fourni, utilise le chemin par défaut.
    """
    if filepath is None:
        filepath = RAW_DIR / "postings.csv"

    filepath = Path(filepath)

    if not filepath.exists():
        raise FileNotFoundError(
            f"Fichier introuvable : {filepath}\n"
            "Télécharge le dataset depuis : https://www.kaggle.com/datasets/arshkon/linkedin-job-postings\n"
            "et place postings.csv dans data/raw/"
        )

    logger.info(f"Chargement de {filepath} ...")
    df = pd.read_csv(filepath, low_memory=False)
    logger.info(f"{len(df):,} offres chargées — {df.shape[1]} colonnes")
    return df


def load_companies(filepath: str | Path = None) -> pd.DataFrame:
    """Charge le fichier des entreprises (companies.csv)."""
    if filepath is None:
        filepath = RAW_DIR / "companies.csv"
    filepath = Path(filepath)
    if not filepath.exists():
        logger.warning(f"Fichier companies introuvable : {filepath}. Ignoré.")
        return pd.DataFrame()
    df = pd.read_csv(filepath, low_memory=False)
    logger.info(f"{len(df):,} entreprises chargées")
    return df


def load_skills(filepath: str | Path = None) -> pd.DataFrame:
    """Charge le fichier des compétences (job_skills.csv)."""
    if filepath is None:
        filepath = RAW_DIR / "job_skills.csv"
    filepath = Path(filepath)
    if not filepath.exists():
        logger.warning(f"Fichier skills introuvable : {filepath}. Ignoré.")
        return pd.DataFrame()
    df = pd.read_csv(filepath, low_memory=False)
    logger.info(f"{len(df):,} lignes de compétences chargées")
    return df


if __name__ == "__main__":
    df_jobs = load_postings()
    print(df_jobs.head())
    print(df_jobs.dtypes)
