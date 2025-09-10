"""
dashboard.py
------------
Dashboard interactif Streamlit + Plotly pour explorer le marché de l'emploi data.

Usage :
    streamlit run src/dashboard.py
"""

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import duckdb
from pathlib import Path

# ─── Config ──────────────────────────────────────────────────────────────────
DB_PATH = Path(__file__).parent.parent / "data" / "processed" / "jobs.duckdb"

st.set_page_config(
    page_title="Job Market Dashboard – Data Roles",
    page_icon="📊",
    layout="wide",
)

# ─── Styles ──────────────────────────────────────────────────────────────────
st.markdown(
    """
<style>
    .metric-card {
        background: #1e1e2e;
        border-radius: 12px;
        padding: 20px;
        text-align: center;
    }
    h1 { color: #cba6f7; }
</style>
""",
    unsafe_allow_html=True,
)


# ─── Data loading ─────────────────────────────────────────────────────────────
@st.cache_resource
def get_conn():
    if not DB_PATH.exists():
        st.error(
            f"Base DuckDB introuvable : {DB_PATH}\nLance d'abord : `python src/pipeline.py`"
        )
        st.stop()
    return duckdb.connect(str(DB_PATH), read_only=True)


@st.cache_data(ttl=3600)
def load_table(sql: str) -> pd.DataFrame:
    conn = get_conn()
    return conn.execute(sql).df()


def q(sql: str) -> pd.DataFrame:
    return load_table(sql)


# ─── Sidebar / Filtres ────────────────────────────────────────────────────────
with st.sidebar:
    st.title("🔍 Filtres")

    roles = q("SELECT DISTINCT data_role FROM jobs ORDER BY data_role")[
        "data_role"
    ].tolist()
    selected_roles = st.multiselect("Rôle data", roles, default=roles)

    years = q("SELECT DISTINCT year FROM jobs WHERE year IS NOT NULL ORDER BY year")[
        "year"
    ].tolist()
    selected_year = st.selectbox("Année", ["Toutes"] + [str(y) for y in years])

    remote_filter = st.radio("Mode de travail", ["Tous", "Remote", "On-site"])

    exp_levels = q(
        "SELECT DISTINCT experience_level FROM jobs ORDER BY experience_level"
    )["experience_level"].tolist()
    selected_exp = st.multiselect("Niveau d'expérience", exp_levels, default=exp_levels)


# ─── WHERE clause dynamique ───────────────────────────────────────────────────
def build_conditions() -> list:
    conditions = []
    if selected_roles:
        roles_str = ", ".join(f"'{r}'" for r in selected_roles)
        conditions.append(f"data_role IN ({roles_str})")
    if selected_year != "Toutes":
        conditions.append(f"year = {selected_year}")
    if remote_filter == "Remote":
        conditions.append("is_remote = TRUE")
    elif remote_filter == "On-site":
        conditions.append("is_remote = FALSE")
    if selected_exp:
        exp_str = ", ".join(f"'{e}'" for e in selected_exp)
        conditions.append(f"experience_level IN ({exp_str})")
    return conditions


def W(*extra):
    """Construit une clause WHERE en combinant filtres sidebar + conditions supplémentaires."""
    all_conds = build_conditions() + list(extra)
    return "WHERE " + " AND ".join(all_conds) if all_conds else ""


# ─── Header ──────────────────────────────────────────────────────────────────
st.title("📊 Job Market Dashboard — Data Roles")
st.markdown("Analyse du marché de l'emploi data à partir des offres LinkedIn")
st.divider()


# ─── KPIs ────────────────────────────────────────────────────────────────────
kpis = q(
    f"""
    SELECT
        COUNT(*)                                       AS total_offers,
        ROUND(AVG(annual_avg_salary))                  AS avg_salary,
        ROUND(100.0 * SUM(is_remote::INT) / COUNT(*), 1) AS pct_remote,
        COUNT(DISTINCT company_name)                   AS n_companies
    FROM jobs {W()}
"""
).iloc[0]

c1, c2, c3, c4 = st.columns(4)
c1.metric("📋 Offres", f"{int(kpis['total_offers']):,}")
c2.metric(
    "💰 Salaire moyen",
    f"${int(kpis['avg_salary'] or 0):,}" if kpis["avg_salary"] else "N/A",
)
c3.metric("🌍 % Remote", f"{kpis['pct_remote']}%")
c4.metric("🏢 Entreprises", f"{int(kpis['n_companies']):,}")

st.divider()


# ─── Row 1 : Répartition rôles + Évolution temporelle ────────────────────────
col1, col2 = st.columns(2)

with col1:
    st.subheader("Répartition par rôle data")
    df_roles = q(
        f"""
        SELECT data_role, COUNT(*) AS n
        FROM jobs {W()}
        GROUP BY data_role ORDER BY n DESC
    """
    )
    fig = px.bar(
        df_roles,
        x="n",
        y="data_role",
        orientation="h",
        color="n",
        color_continuous_scale="Purples",
        labels={"n": "Nombre d'offres", "data_role": ""},
    )
    fig.update_layout(coloraxis_showscale=False, plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.subheader("Évolution mensuelle des offres")
    df_time = q(
        f"""
        SELECT year, month, COUNT(*) AS n
        FROM jobs {W("year IS NOT NULL", "month IS NOT NULL")}
        GROUP BY year, month ORDER BY year, month
    """
    )
    if not df_time.empty:
        df_time["date"] = pd.to_datetime(df_time[["year", "month"]].assign(day=1))
        fig2 = px.line(
            df_time,
            x="date",
            y="n",
            labels={"date": "", "n": "Offres publiées"},
            color_discrete_sequence=["#cba6f7"],
        )
        fig2.update_layout(plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig2, use_container_width=True)


# ─── Row 2 : Salaires + Top compétences ──────────────────────────────────────
col3, col4 = st.columns(2)

with col3:
    st.subheader("Salaire annuel moyen par rôle (USD)")
    df_salary = q(
        f"""
        SELECT data_role,
               ROUND(AVG(annual_min_salary)) AS min_sal,
               ROUND(AVG(annual_avg_salary)) AS avg_sal,
               ROUND(AVG(annual_max_salary)) AS max_sal,
               COUNT(*) AS n
        FROM jobs {W("annual_avg_salary IS NOT NULL")}
        GROUP BY data_role HAVING n >= 5
        ORDER BY avg_sal DESC
    """
    )
    if not df_salary.empty:
        fig3 = go.Figure()
        fig3.add_trace(
            go.Bar(
                name="Min",
                x=df_salary["data_role"],
                y=df_salary["min_sal"],
                marker_color="#45475a",
            )
        )
        fig3.add_trace(
            go.Bar(
                name="Avg",
                x=df_salary["data_role"],
                y=df_salary["avg_sal"],
                marker_color="#cba6f7",
            )
        )
        fig3.add_trace(
            go.Bar(
                name="Max",
                x=df_salary["data_role"],
                y=df_salary["max_sal"],
                marker_color="#89dceb",
            )
        )
        fig3.update_layout(
            barmode="group",
            plot_bgcolor="rgba(0,0,0,0)",
            yaxis_tickprefix="$",
            yaxis_tickformat=",",
            legend=dict(orientation="h", yanchor="bottom", y=1.02),
        )
        st.plotly_chart(fig3, use_container_width=True)

with col4:
    st.subheader("Top 15 compétences les plus demandées")
    df_skills = q(
        "SELECT skill, count FROM skills_summary ORDER BY count DESC LIMIT 15"
    )
    if not df_skills.empty:
        fig4 = px.bar(
            df_skills,
            x="count",
            y="skill",
            orientation="h",
            color="count",
            color_continuous_scale="Teal",
            labels={"count": "Mentions", "skill": ""},
        )
        fig4.update_layout(coloraxis_showscale=False, plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig4, use_container_width=True)


# ─── Row 3 : Géographie + Remote vs On-site ───────────────────────────────────
col5, col6 = st.columns(2)

with col5:
    st.subheader("Top 15 états par nombre d'offres")
    df_geo = q(
        f"""
        SELECT state, COUNT(*) AS n
        FROM jobs {W("state IS NOT NULL", "state != ''")}
        GROUP BY state ORDER BY n DESC LIMIT 15
    """
    )
    if not df_geo.empty:
        fig5 = px.bar(
            df_geo,
            x="n",
            y="state",
            orientation="h",
            color="n",
            color_continuous_scale="Oranges",
            labels={"n": "Offres", "state": ""},
        )
        fig5.update_layout(coloraxis_showscale=False, plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig5, use_container_width=True)

with col6:
    st.subheader("Remote vs On-site par rôle")
    df_remote = q(
        f"""
        SELECT data_role,
               SUM(is_remote::INT)              AS remote,
               COUNT(*) - SUM(is_remote::INT)   AS onsite
        FROM jobs {W()}
        GROUP BY data_role ORDER BY remote DESC
    """
    )
    if not df_remote.empty:
        fig6 = go.Figure()
        fig6.add_trace(
            go.Bar(
                name="Remote",
                x=df_remote["data_role"],
                y=df_remote["remote"],
                marker_color="#a6e3a1",
            )
        )
        fig6.add_trace(
            go.Bar(
                name="On-site",
                x=df_remote["data_role"],
                y=df_remote["onsite"],
                marker_color="#f38ba8",
            )
        )
        fig6.update_layout(barmode="stack", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig6, use_container_width=True)


# ─── Row 4 : Tableau détaillé ────────────────────────────────────────────────
st.subheader("📋 Données détaillées")
df_table = q(
    f"""
    SELECT title, company_name, city, state, data_role,
           experience_level, work_type, is_remote,
           annual_avg_salary, listed_time
    FROM jobs {W()}
    ORDER BY listed_time DESC
    LIMIT 500
"""
)
st.dataframe(
    df_table,
    use_container_width=True,
    column_config={
        "annual_avg_salary": st.column_config.NumberColumn("Salaire ($)", format="$%d"),
        "is_remote": st.column_config.CheckboxColumn("Remote"),
        "listed_time": st.column_config.DatetimeColumn("Date", format="DD/MM/YYYY"),
    },
)

st.markdown("---")
st.caption(
    "Source : LinkedIn Job Postings — Kaggle | Pipeline ETL : Python + DuckDB | Dashboard : Streamlit + Plotly"
)
