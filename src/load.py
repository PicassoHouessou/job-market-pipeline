"""
load.py
-------
Étape 3 du pipeline ETL : chargement dans DuckDB.
DuckDB est léger, sans serveur, et parfait pour des projets analytiques locaux.
"""

import duckdb
import pandas as pd
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

DB_PATH = Path(__file__).parent.parent / "data" / "processed" / "jobs.duckdb"


def get_connection(db_path: str | Path = None) -> duckdb.DuckDBPyConnection:
    """Retourne une connexion DuckDB (crée le fichier si inexistant)."""
    db_path = Path(db_path or DB_PATH)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = duckdb.connect(str(db_path))
    logger.info(f"Connexion DuckDB : {db_path}")
    return conn


def create_schema(conn: duckdb.DuckDBPyConnection) -> None:
    """Crée les tables si elles n'existent pas."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            job_id              VARCHAR PRIMARY KEY,
            title               VARCHAR,
            company_name        VARCHAR,
            city                VARCHAR,
            state               VARCHAR,
            data_role           VARCHAR,
            experience_level    VARCHAR,
            work_type           VARCHAR,
            is_remote           BOOLEAN,
            annual_min_salary   DOUBLE,
            annual_max_salary   DOUBLE,
            annual_avg_salary   DOUBLE,
            applies             INTEGER,
            views               INTEGER,
            listed_time         TIMESTAMP,
            year                INTEGER,
            month               INTEGER,
            week                INTEGER
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS skills_summary (
            skill   VARCHAR PRIMARY KEY,
            count   INTEGER
        )
    """)

    logger.info("Schéma créé / vérifié.")


def load_jobs(conn: duckdb.DuckDBPyConnection, df: pd.DataFrame) -> int:
    """
    Insère les offres dans la table jobs.
    Utilise INSERT OR REPLACE pour l'idempotence.
    """
    cols = [
        "job_id", "title", "company_name", "city", "state",
        "data_role", "experience_level", "work_type", "is_remote",
        "annual_min_salary", "annual_max_salary", "annual_avg_salary",
        "applies", "views", "listed_time", "year", "month", "week"
    ]
    available = [c for c in cols if c in df.columns]
    df_to_load = df[available].drop_duplicates(subset=["job_id"] if "job_id" in available else None)

    # DuckDB peut insérer directement depuis un DataFrame
    conn.execute("DELETE FROM jobs")   # full refresh (simple pour un projet perso)
    conn.execute("INSERT INTO jobs SELECT * FROM df_to_load")

    count = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
    logger.info(f"{count:,} offres chargées dans DuckDB.")
    return count


def load_skills(conn: duckdb.DuckDBPyConnection, skills_df: pd.DataFrame) -> None:
    """Insère le résumé des compétences."""
    conn.execute("DELETE FROM skills_summary")
    conn.execute("INSERT INTO skills_summary SELECT skill, count FROM skills_df")
    logger.info("Compétences chargées dans DuckDB.")


def query(conn: duckdb.DuckDBPyConnection, sql: str) -> pd.DataFrame:
    """Exécute une requête SQL et retourne un DataFrame."""
    return conn.execute(sql).df()


def run_full_load(df_jobs: pd.DataFrame, skills_df: pd.DataFrame, db_path: str | Path = None) -> duckdb.DuckDBPyConnection:
    """Orchestrateur : crée le schéma et charge toutes les tables."""
    conn = get_connection(db_path)
    create_schema(conn)
    load_jobs(conn, df_jobs)
    if not skills_df.empty:
        load_skills(conn, skills_df)
    return conn


if __name__ == "__main__":
    from extract import load_postings
    from transform import clean_postings, extract_skills, aggregate_skills

    df_raw   = load_postings()
    df_clean = clean_postings(df_raw)
    skills_raw = extract_skills(df_clean)
    skills_agg = aggregate_skills(skills_raw)

    conn = run_full_load(df_clean, skills_agg)

    # Vérification rapide
    print(query(conn, "SELECT data_role, COUNT(*) as n FROM jobs GROUP BY data_role ORDER BY n DESC"))
    print(query(conn, "SELECT * FROM skills_summary LIMIT 10"))
