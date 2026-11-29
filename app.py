"""Tableau de bord principal de l'étude Stack Overflow 2026."""
import pandas as pd
import plotly.express as px
import streamlit as st

from analyse.chargement import charger
from analyse.affichage import GRIS, ACCENT, SEUIL, assez_de_reponses, legende_population

st.set_page_config(page_title="Garder ses développeurs", layout="wide")
st.title("Garder ses développeurs")
st.write("À quel moment de la carrière faut-il agir, et sur quoi ? Ce que disent les développeurs "
         "de l'enquête Stack Overflow 2026, pour la DRH d'une ESN lyonnaise.")

try:
    from analyse.population import preparer
except ImportError:
    st.info("La préparation commune des données (preparer) n'est pas encore disponible.")
    st.stop()


@st.cache_data
def donnees():
    return preparer(charger(2026))


ZONES = ["France", "Pays frontaliers", "Reste de l'Europe", "Reste du monde", "Pays non renseigné"]
SECTEURS = ["ESN", "Éditeur de logiciels", "Autre secteur"]

# Les clés des widgets sont distinctes des clés persistantes de session.
# Streamlit peut supprimer les clés des widgets en changeant de page.
def memoriser(cle):
    st.session_state[cle] = st.session_state["_" + cle].copy()


st.sidebar.header("Filtres communs")
for cle, titre, options, defaut in [
    ("zones", "Zone", ZONES, ZONES[:2]),
    ("secteurs", "Secteur", SECTEURS, SECTEURS),
]:
    st.session_state.setdefault(cle, defaut.copy())
    st.session_state["_" + cle] = st.session_state[cle].copy()
    st.sidebar.multiselect(titre, options, key="_" + cle,
                           on_change=memoriser, args=(cle,))
st.sidebar.caption("Ces filtres s'appliquent à toutes les pages.")

# Le message pour la DRH : la synthèse des cinq axes, sur la population par défaut
with st.container(border=True):
    st.markdown("#### :material/lightbulb: Le message pour la DRH")
    st.markdown(
        "- **Le creux arrive entre 2 et 10 ans d'expérience** : la satisfaction y est la plus basse "
        "(autour de 6,8 / 10) et le sentiment de stagnation culmine chez les 7-10 ans (68 %).\n"
        "- **Ce qui pèse, c'est le quotidien** : l'épuisement est la première cause de stagnation (30 %) "
        "et l'organisation des missions (priorités floues, organisation inefficace) est ce qui gêne le plus (34 %). "
        "Le manque d'évolution n'arrive qu'en 4ᵉ cause (14 %).\n"
        "- **Le télétravail change peu la satisfaction** (0,3 point d'écart entre les modes de travail), "
        "le budget de l'équipe compte davantage (1,1 point).\n"
        "- **Où investir en priorité : clarifier les priorités et alléger la charge des missions**, puis ouvrir "
        "des perspectives d'évolution. Le message de départ est nuancé : évoluer compte, mais l'organisation "
        "du travail d'abord."
    )
    st.caption("Synthèse des cinq axes, calculée sur la France et les pays frontaliers, tous secteurs "
               "(3 376 répondants). Les chiffres et figures ci-dessous suivent les filtres de la barre latérale.")

base = donnees()
df = base[base["Zone"].isin(st.session_state["zones"]) &
          base["Secteur"].isin(st.session_state["secteurs"])].copy()
qui = ("Développeurs en emploi · Zones : " + ", ".join(st.session_state["zones"]) +
       " · Secteurs : " + ", ".join(st.session_state["secteurs"]))

if not st.session_state["zones"] or not st.session_state["secteurs"]:
    st.info("Choisissez au moins une zone et un secteur dans la barre latérale.")
    st.stop()
if not assez_de_reponses(df):
    st.info(f"Effectif trop faible : {len(df)} répondants avec ces filtres (il en faut au moins {SEUIL}).")
    st.stop()

# Chaque indicateur utilise uniquement les réponses valides à sa question.
df["JobSat"] = pd.to_numeric(df["JobSat"], errors="coerce")
sat = df[df["JobSat"].between(0, 10)].copy()
stag = df[df["JobSatComplacent"].notna() & df["JobSatComplacent"].astype(str).str.strip().ne("")].copy()
stag["stagnation"] = stag["JobSatComplacent"].ne("I do not feel complacent")


def format_nombre(valeur, decimales=1):
    return f"{valeur:.{decimales}f}".replace(".", ",")


def format_entier(valeur):
    return f"{valeur:,}".replace(",", " ")


c1, c2, c3 = st.columns(3)
c1.metric("Satisfaction moyenne", format_nombre(sat["JobSat"].mean()) + " / 10" if assez_de_reponses(sat) else "—",
          help=f"{format_entier(len(sat))} réponses valides, note de 0 à 10", border=True)
c2.metric("Part en stagnation", format_nombre(100 * stag["stagnation"].mean()) + " %" if assez_de_reponses(stag) else "—",
          help=f"{format_entier(len(stag))} réponses valides, soit {100 * len(stag) / len(df):.0f} % de la sélection",
          border=True)
c3.metric("Nombre de répondants", format_entier(len(df)), help="Population après les filtres communs", border=True)


def figure_experience(source, colonne, pourcentage=False):
    # On ne montre que les tranches comportant au moins 50 réponses valides.
    source = source.dropna(subset=["Tranche_experience"])
    stats = (source.groupby("Tranche_experience", observed=True, sort=True)[colonne]
             .agg(valeur="mean", repondants="size").reset_index())
    stats = stats[stats["repondants"] >= SEUIL].copy()
    if stats.empty:
        st.subheader("Selon l'expérience")
        st.info("Effectif trop faible par tranche d'expérience")
        return
    maximum = 100 if pourcentage else 10
    stats["valeur"] *= 100 if pourcentage else 1
    suffixe = " %" if pourcentage else " / 10"
    stats["etiquette"] = stats["valeur"].map(lambda v: format_nombre(v, 0 if pourcentage else 1) + suffixe)
    # Titre calculé à partir des données filtrées, pas d'affirmation prédéfinie.
    indice = stats["valeur"].idxmax() if pourcentage else stats["valeur"].idxmin()
    point = stats.loc[indice]
    tranche = str(point["Tranche_experience"])
    if pourcentage:
        st.subheader(f"La stagnation culmine chez les {tranche} ans d'expérience : {point['etiquette']}")
    else:
        st.subheader(f"La satisfaction est au plus bas chez les {tranche} ans : {point['etiquette']}")
    fig = px.bar(stats, x="Tranche_experience", y="valeur", text="etiquette",
                 custom_data=["repondants"], labels={"Tranche_experience": "Années d'expérience"})
    fig.update_traces(marker_color=[ACCENT if i == indice else GRIS for i in stats.index],
                      textposition="outside", cliponaxis=False,
                      hovertemplate="%{x} ans<br>%{text}<br>%{customdata[0]} répondants<extra></extra>")
    fig.update_layout(showlegend=False, plot_bgcolor="rgba(0,0,0,0)",
                      paper_bgcolor="rgba(0,0,0,0)", height=320,
                      margin=dict(t=20, b=10, l=10, r=10),
                      yaxis=dict(range=[0, maximum * 1.08], visible=False),
                      xaxis=dict(showline=False, title="Années d'expérience"))
    st.plotly_chart(fig, width="stretch")
    affichees = source[source["Tranche_experience"].isin(stats["Tranche_experience"])]
    st.caption(legende_population(affichees, qui, 2026))
    st.caption(f"En couleur : la tranche {'la plus haute' if pourcentage else 'la plus basse'}. "
               f"Tranches de moins de {SEUIL} réponses valides non affichées.")


gauche, droite = st.columns(2)
with gauche.container(border=True):
    figure_experience(sat, "JobSat")
with droite.container(border=True):
    figure_experience(stag, "stagnation", pourcentage=True)

# Le détail de chaque axe, une page par axe
st.markdown("#### Le détail par axe")
liens = st.columns(5)
for colonne_lien, (page, nom, icone) in zip(liens, [
    ("pages/1_Satisfaction.py", "1. Satisfaction", ":material/sentiment_satisfied:"),
    ("pages/2_Stagnation.py", "2. Stagnation", ":material/trending_flat:"),
    ("pages/3_Ce_qui_aide_et_gene.py", "3. Aide et gêne", ":material/balance:"),
    ("pages/4_Evoluer.py", "4. Évoluer", ":material/school:"),
    ("pages/5_Teletravail.py", "5. Télétravail", ":material/home_work:"),
]):
    with colonne_lien.container(border=True):
        st.page_link(page, label=nom, icon=icone, width="stretch")

with st.expander("Méthode et limites"):
    st.markdown(
        "- **Population :** les personnes qui codent dans leur travail et ont un emploi, salariées ou "
        "indépendantes (`analyse/population.py`).\n"
        "- **Stagnation :** toute réponse à `JobSatComplacent` sauf « pas de sentiment de stagnation », "
        "calculée sur ceux qui ont répondu (moins de la moitié des personnes).\n"
        f"- **Seuil :** aucun chiffre n'est affiché pour un groupe de moins de {SEUIL} répondants.\n"
        "- **Limites :** les réponses sont volontaires, non représentatives de tous les développeurs. "
        "L'enquête ne mesure pas les départs et ne permet pas de conclure à une causalité."
    )
