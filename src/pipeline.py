"""
pipeline.py
-----------
Orchestrateur du pipeline ETL complet.
Lance extract → transform → load en une seule commande.

Usage :
    python src/pipeline.py
    python src/pipeline.py --input data/raw/postings.csv --db data/processed/jobs.duckdb
"""

import argparse
import logging
import time
from pathlib import Path

from extract import load_postings, load_companies
from transform import clean_postings, extract_skills, aggregate_skills
from load import run_full_load, query

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


def run_pipeline(input_path: str = None, db_path: str = None) -> None:
    start = time.time()
    logger.info("=" * 50)
    logger.info("  PIPELINE ETL — Job Market Analysis")
    logger.info("=" * 50)

    # ── EXTRACT ──────────────────────────────────────────
    logger.info("[1/3] EXTRACT")
    df_raw = load_postings(input_path)

    # ── TRANSFORM ────────────────────────────────────────
    logger.info("[2/3] TRANSFORM")
    df_clean   = clean_postings(df_raw)
    skills_raw = extract_skills(df_clean)
    skills_agg = aggregate_skills(skills_raw)

    # ── LOAD ─────────────────────────────────────────────
    logger.info("[3/3] LOAD")
    conn = run_full_load(df_clean, skills_agg, db_path)

    # ── RÉSUMÉ ───────────────────────────────────────────
    elapsed = time.time() - start
    logger.info(f"\n✅ Pipeline terminé en {elapsed:.1f}s")
    logger.info("\n── Répartition par rôle ──")
    print(query(conn, "SELECT data_role, COUNT(*) as n FROM jobs GROUP BY data_role ORDER BY n DESC"))
    logger.info("\n── Top 10 compétences ──")
    print(query(conn, "SELECT * FROM skills_summary ORDER BY count DESC LIMIT 10"))
    logger.info("\n── Salaire moyen par rôle ──")
    print(query(conn, """
        SELECT data_role,
               ROUND(AVG(annual_avg_salary)) as avg_salary,
               COUNT(*) as n_offers
        FROM jobs
        WHERE annual_avg_salary IS NOT NULL
        GROUP BY data_role
        ORDER BY avg_salary DESC
    """))
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Pipeline ETL Job Market")
    parser.add_argument("--input", type=str, default=None, help="Chemin vers postings.csv")
    parser.add_argument("--db",    type=str, default=None, help="Chemin vers la base DuckDB")
    args = parser.parse_args()
    run_pipeline(args.input, args.db)
