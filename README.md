# Job Market Pipeline 

> **Pipeline ETL + Dashboard analytique** sur le marché de l'emploi data (Data Engineer, Data Analyst, BI, Data Scientist) construit à partir des offres LinkedIn.

![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)
![DuckDB](https://img.shields.io/badge/DuckDB-0.10+-yellow?logo=duckdb)
![Streamlit](https://img.shields.io/badge/Streamlit-1.32+-red?logo=streamlit)
![Plotly](https://img.shields.io/badge/Plotly-5.18+-blue?logo=plotly)

![alt text](assets/image.png)
![alt text](assets/image2.png)
![alt text](assets/image3.png)
![alt text](assets/image4.png)

## Objectif

Ce projet démontre la construction d'un **pipeline de données end-to-end** :

1. **Extract** — Chargement des données brutes (CSV Kaggle)
2. **Transform** — Nettoyage, normalisation des salaires, classification des rôles, extraction des compétences
3. **Load** — Stockage analytique dans **DuckDB** (OLAP sans serveur)
4. **Visualise** — Dashboard interactif **Streamlit + Plotly** avec filtres dynamiques

## Aperçu du dashboard

> _Lance le dashboard et prends une capture pour l'ajouter ici._
> ```bash
> streamlit run src/dashboard.py
> ```

## Architecture du projet

```
job-market-pipeline/
│
├── data/
│   ├── raw/                    # Données brutes (non versionnées)
│   │   └── postings.csv        # ← à télécharger depuis Kaggle
│   └── processed/              # Outputs du pipeline
│       └── jobs.duckdb         # Base analytique
│
├── src/
│   ├── extract.py              # Chargement des CSV sources
│   ├── transform.py            # Nettoyage & feature engineering
│   ├── load.py                 # Écriture dans DuckDB
│   ├── pipeline.py             # Orchestrateur ETL (point d'entrée)
│   └── dashboard.py            # App Streamlit
│
├── notebooks/
│   └── eda.py                  # Analyse exploratoire (Jupytext)
│
├── requirements.txt
└── README.md
```

## Installation

```bash
# 1. Cloner le repo
git clone https://github.com/ton-username/job-market-pipeline.git
cd job-market-pipeline

# 2. Créer un environnement virtuel
python -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate

# 3. Installer les dépendances
pip install -r requirements.txt
```

## Dataset

Ce projet utilise le dataset **LinkedIn Job Postings** disponible sur Kaggle :

[arshkon/linkedin-job-postings](https://www.kaggle.com/datasets/arshkon/linkedin-job-postings)

Après téléchargement, placer `postings.csv` dans `data/raw/`.

> **Note** : Le fichier CSV n'est pas versionné (`.gitignore`). Les données sont reproductibles via le lien Kaggle.


## Utilisation

### 1. Lancer le pipeline ETL

```bash
python src/pipeline.py
# Options :
python src/pipeline.py --input data/raw/postings.csv --db data/processed/jobs.duckdb
```

Sortie attendue :

```
08:42:01 [INFO] ══ PIPELINE ETL — Job Market Analysis ══
08:42:01 [INFO] [1/3] EXTRACT — 33 000 offres chargées
08:42:03 [INFO] [2/3] TRANSFORM — Nettoyage terminé
08:42:05 [INFO] [3/3] LOAD — 33 000 offres dans DuckDB
✅ Pipeline terminé en 4.2s
```

### 2. Lancer le dashboard

```bash
streamlit run src/dashboard.py
```

Ouvre `http://localhost:8501` dans ton navigateur.

## 🔍 Analyses disponibles

| Visualisation | Description |
|---|---|
| KPIs | Nombre total d'offres, salaire moyen, % remote, nb entreprises |
| Rôles | Distribution des postes data (Engineer, Analyst, Scientist…) |
| Évolution | Tendance mensuelle des publications d'offres |
| Salaires | Box plots et comparaison min/avg/max par rôle |
| Compétences | Top 15 technologies et outils mentionnés |
| Géographie | Concentration par état (USA) |
| Remote | Taux de télétravail par rôle |
| Tableau | Données brutes filtrées et exportables |

## Stack technique

| Couche | Outil |
|---|---|
| Langage | Python 3.11+ |
| Transformation | Pandas, NumPy |
| Stockage | DuckDB (OLAP SQL embarqué) |
| Dashboard | Streamlit |
| Visualisation | Plotly, Seaborn, Matplotlib |
| EDA | Jupytext |
| Qualité code | Ruff, Black |


## Choix techniques

**Pourquoi DuckDB ?**
DuckDB est un moteur OLAP embarqué, sans serveur, très performant sur des fichiers de quelques millions de lignes. Il supporte le SQL analytique complet (fenêtres, agrégations, jointures) et s'intègre nativement avec Pandas. Parfait pour un projet data standalone sans infrastructure.

**Pourquoi Streamlit ?**
Streamlit permet de créer un dashboard interactif full-Python sans toucher à HTML/JS. Il est idéal pour prototyper rapidement des outils d'exploration de données et pour les projets portfolio.


## Conclusion

**Un marché en pleine croissance, mais concentré géographiquement.**
Avec près de 124 000 offres analysées, la demande de profils data est massive — mais elle reste très concentrée en Californie et au Texas, qui représentent à eux deux une part disproportionnée des opportunités. Pour quelqu'un qui cherche un poste en dehors de ces hubs, New York, la Floride et l'Illinois offrent les meilleures alternatives.

**Le télétravail reste minoritaire.**
Seulement 12% des offres proposent du remote, ce qui tranche avec l'image "full-remote" souvent associée aux métiers de la tech. Le retour au bureau est une réalité dans le monde data, surtout dans les grandes entreprises.

**Les salaires varient énormément selon le rôle.**
Les Analytics Engineers et ML Engineers sont les profils les mieux rémunérés, avec des salaires pouvant dépasser $200k. Les Data Analysts, bien que très demandés, restent en bas de la fourchette autour de $100k. L'écart entre junior et senior est considérable — le niveau d'expérience est le premier facteur de rémunération.

**AWS, SQL et Python restent la base attendue.**
Quelle que soit la spécialisation, ces trois compétences apparaissent dans la quasi-totalité des offres. Scala et les outils cloud (GCP, Azure) deviennent des différenciateurs pour les profils plus techniques, tandis que Tableau et Power BI sont incontournables côté analyse et BI.

**La demande réelle est plus large que les titres.**
La majorité des offres n'utilisent pas des intitulés standardisés comme "Data Engineer" ou "Data Scientist" — beaucoup de postes data se cachent derrière des titres plus génériques. Cela signifie que le marché est probablement encore plus large que ce que les chiffres montrent.
