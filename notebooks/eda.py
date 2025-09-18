# %% [markdown]
# # 🔍 Exploratory Data Analysis — Job Market Data Roles
# 
# Ce notebook explore le dataset LinkedIn Job Postings pour comprendre :
# - La distribution des rôles data
# - Les tendances salariales
# - Les compétences les plus demandées
# - La géographie et le travail remote
#
# **Pré-requis** : avoir lancé `python src/pipeline.py` au préalable.

# %%
import duckdb
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
from pathlib import Path

sns.set_theme(style="darkgrid", palette="muted")
DB_PATH = Path("../data/processed/jobs.duckdb")

conn = duckdb.connect(str(DB_PATH), read_only=True)

def q(sql): return conn.execute(sql).df()

# %%
# ── Vue d'ensemble ────────────────────────────────────────────────────────────
overview = q("SELECT COUNT(*) AS n_jobs, COUNT(DISTINCT company_name) AS n_companies, COUNT(DISTINCT state) AS n_states FROM jobs")
print(overview.T)

# %% [markdown]
# ## 1. Distribution des rôles data

# %%
df_roles = q("SELECT data_role, COUNT(*) AS n FROM jobs GROUP BY data_role ORDER BY n DESC")
fig, ax = plt.subplots(figsize=(10, 5))
sns.barplot(data=df_roles, x="n", y="data_role", palette="mako", ax=ax)
ax.set_title("Nombre d'offres par rôle data", fontsize=14, fontweight="bold")
ax.set_xlabel("Nombre d'offres")
ax.set_ylabel("")
plt.tight_layout()
plt.savefig("../data/processed/roles_distribution.png", dpi=150)
plt.show()

# %% [markdown]
# ## 2. Analyse salariale

# %%
df_salary = q("""
    SELECT data_role, annual_avg_salary
    FROM jobs
    WHERE annual_avg_salary IS NOT NULL
""")

fig, ax = plt.subplots(figsize=(12, 6))
sns.boxplot(
    data=df_salary,
    x="annual_avg_salary",
    y="data_role",
    palette="Set2",
    ax=ax,
    order=df_salary.groupby("data_role")["annual_avg_salary"].median().sort_values(ascending=False).index
)
ax.set_title("Distribution des salaires annuels par rôle (USD)", fontsize=14, fontweight="bold")
ax.set_xlabel("Salaire annuel ($)")
ax.set_ylabel("")
ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"${x:,.0f}"))
plt.tight_layout()
plt.savefig("../data/processed/salary_boxplot.png", dpi=150)
plt.show()

# %%
print(df_salary.groupby("data_role")["annual_avg_salary"].describe().round(0))

# %% [markdown]
# ## 3. Top compétences demandées

# %%
df_skills = q("SELECT skill, count FROM skills_summary ORDER BY count DESC LIMIT 20")

fig, ax = plt.subplots(figsize=(10, 7))
sns.barplot(data=df_skills, x="count", y="skill", palette="viridis", ax=ax)
ax.set_title("Top 20 compétences les plus demandées", fontsize=14, fontweight="bold")
ax.set_xlabel("Mentions dans les offres")
ax.set_ylabel("")
plt.tight_layout()
plt.savefig("../data/processed/top_skills.png", dpi=150)
plt.show()

# %% [markdown]
# ## 4. Géographie — Top états

# %%
df_geo = q("""
    SELECT state, COUNT(*) AS n
    FROM jobs
    WHERE state IS NOT NULL AND state != ''
    GROUP BY state ORDER BY n DESC LIMIT 15
""")

fig = px.choropleth(
    df_geo, locations="state", locationmode="USA-states",
    color="n", scope="usa",
    title="Concentration des offres data par état",
    color_continuous_scale="Purples",
    labels={"n": "Offres"},
)
fig.write_html("../data/processed/geo_map.html")
fig.show()

# %% [markdown]
# ## 5. Remote vs On-site

# %%
df_remote = q("""
    SELECT
        is_remote,
        COUNT(*) AS n,
        ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct
    FROM jobs
    GROUP BY is_remote
""")
print(df_remote)

fig, ax = plt.subplots(figsize=(6, 6))
ax.pie(
    df_remote["n"],
    labels=["On-site", "Remote"],
    autopct="%1.1f%%",
    colors=["#f38ba8", "#a6e3a1"],
    startangle=90,
)
ax.set_title("Répartition Remote / On-site", fontsize=13, fontweight="bold")
plt.tight_layout()
plt.savefig("../data/processed/remote_pie.png", dpi=150)
plt.show()

# %% [markdown]
# ## 6. Évolution mensuelle des offres

# %%
df_time = q("""
    SELECT year, month, COUNT(*) AS n
    FROM jobs
    WHERE year IS NOT NULL AND month IS NOT NULL
    GROUP BY year, month ORDER BY year, month
""")
df_time["date"] = pd.to_datetime(df_time[["year", "month"]].assign(day=1))

fig, ax = plt.subplots(figsize=(12, 5))
ax.plot(df_time["date"], df_time["n"], marker="o", linewidth=2, color="#cba6f7")
ax.fill_between(df_time["date"], df_time["n"], alpha=0.2, color="#cba6f7")
ax.set_title("Évolution du nombre d'offres publiées", fontsize=14, fontweight="bold")
ax.set_xlabel("")
ax.set_ylabel("Offres publiées")
plt.tight_layout()
plt.savefig("../data/processed/time_series.png", dpi=150)
plt.show()

# %%
print("\n✅ EDA terminée — graphiques sauvegardés dans data/processed/")
conn.close()
