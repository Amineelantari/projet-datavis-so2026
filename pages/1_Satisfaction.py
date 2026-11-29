# 1_Satisfaction.py
# Axe 1 : la satisfaction au fil de la carrière (Amine).
# L'affichage avec Streamlit ; les calculs sont dans analyse/axe_1.py.

import plotly.express as px
import streamlit as st

from analyse.affichage import ACCENT, GRIS, SEUIL, legende_population
from analyse.axe_1 import (
    SEUIL_TRES_SATISFAIT,
    comparaison_2025,
    population_2025,
    satisfaction_globale_par_secteur,
    satisfaction_par_experience,
    satisfaction_par_secteur,
)
from analyse.chargement import charger
from analyse.population import TRANCHES_EXPERIENCE, preparer

st.set_page_config(page_title="La satisfaction au fil de la carrière", layout="wide")

# valeurs par défaut des filtres communs, si la page est ouverte avant le tableau de bord
ZONES_DEFAUT = ["France", "Pays frontaliers"]
SECTEURS_DEFAUT = ["ESN", "Éditeur de logiciels", "Autre secteur"]
COULEURS_SECTEURS = {"ESN": ACCENT, "Éditeur de logiciels": "#8C8C8C", "Autre secteur": GRIS}
# le secteur dans une phrase : « en ESN », « chez les éditeurs de logiciels »...
DANS_LE_SECTEUR = {
    "ESN": "en ESN",
    "Éditeur de logiciels": "chez les éditeurs de logiciels",
    "Autre secteur": "dans les autres secteurs",
}


@st.cache_data
def donnees_2026():
    # chargé une seule fois, puis gardé en mémoire
    return preparer(charger(2026))


@st.cache_data
def donnees_2025():
    # population 2025 définie comme en 2026, d'après HARMONISATION.md
    return population_2025(charger(2025))


def virgule(nombre):
    # 6.84 -> « 6,8 »
    return f"{nombre:.1f}".replace(".", ",")


def pourcent(part):
    # 0.42 -> « 42 % »
    return f"{part * 100:.0f} %"


def texte_zones(zones):
    # ["France", "Pays frontaliers"] -> « France et pays frontaliers »
    noms = [z if z == "France" else z[0].lower() + z[1:] for z in zones]
    return " et ".join(noms) if len(noms) <= 2 else ", ".join(noms[:-1]) + " et " + noms[-1]


def mise_en_forme(fig, hauteur=360):
    # désencombrer : pas de titre de légende, légende au-dessus du graphique,
    # valeurs écrites au bout des barres, nombre de répondants au survol
    # pas de fond ni de grille forcés, pour que le graphique suive le thème clair ou sombre
    fig.update_layout(
        margin=dict(t=40, b=10),
        legend_title_text="",
        legend=dict(orientation="h", x=0, y=1.12),
        separators=", ",  # virgule pour les décimales, à la française
        height=hauteur,
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_yaxes(title=None)
    return fig


# Les filtres communs, choisis sur le tableau de bord (app.py)
zones = st.session_state.get("zones", ZONES_DEFAUT)
secteurs = st.session_state.get("secteurs", SECTEURS_DEFAUT)

st.title("La satisfaction au fil de la carrière")
st.write("À quel moment de la carrière la satisfaction des développeurs baisse-t-elle ?")

# Le filtre propre à l'axe : l'indicateur affiché
with st.container(border=True):
    indicateur = st.segmented_control(
        "Indicateur",
        ["Satisfaction moyenne sur 10", f"Part de très satisfaits ({SEUIL_TRES_SATISFAIT} ou plus)"],
        default="Satisfaction moyenne sur 10",
        required=True,
        key="axe1_indicateur",
    )
    st.caption(
        f"Filtres communs, à changer sur le tableau de bord · Zones : {', '.join(zones) or 'aucune'} · "
        f"Secteurs : {', '.join(secteurs) or 'aucun'}"
    )

if not zones or not secteurs:
    st.info("Choisissez au moins une zone et un secteur sur le tableau de bord.")
    st.stop()

colonne = "moyenne" if indicateur.startswith("Satisfaction") else "part_tres_satisfaits"
formater = virgule if colonne == "moyenne" else pourcent
suffixe = " / 10" if colonne == "moyenne" else ""
echelle = dict(range=[0, 10.5]) if colonne == "moyenne" else dict(range=[0, 1.05], tickformat=".0%")
survol = "%{x} ans<br>%{text}<br>%{customdata[0]} répondants<extra></extra>"

df = donnees_2026()
filtre = df[df["Zone"].isin(zones) & df["Secteur"].isin(secteurs)]
avec_note = filtre[filtre["JobSat"].notna()]
qui = f"Développeurs en emploi ({texte_zones(zones)}) ayant donné leur satisfaction"

if len(avec_note) < SEUIL:
    st.info(f"Effectif trop faible : {len(avec_note)} répondants avec ces filtres (il en faut au moins {SEUIL}).")
    st.stop()

# Les calculs (analyse/axe_1.py)
par_experience = satisfaction_par_experience(filtre)
par_experience["valeur"] = par_experience[colonne].where(par_experience["repondants"] >= SEUIL)
visibles = par_experience.dropna(subset=["valeur"])

# Chiffres clés
ensemble = avec_note["JobSat"]
st.badge(f"{len(avec_note):,} répondants".replace(",", " "), icon=":material/group:", color="gray")
c1, c2, c3 = st.columns(3)
c1.metric("Satisfaction moyenne", virgule(ensemble.mean()) + " / 10", border=True,
          help="Note de 0 à 10 donnée à son emploi actuel (JobSat)")
c2.metric(f"Très satisfaits ({SEUIL_TRES_SATISFAIT} ou plus)", pourcent((ensemble >= SEUIL_TRES_SATISFAIT).mean()),
          border=True)
if len(visibles) >= 2:
    bas = visibles.loc[visibles["valeur"].idxmin()]
    haut = visibles.loc[visibles["valeur"].idxmax()]
    c3.metric(f"Au plus bas : {bas['Tranche_experience']} ans", formater(bas["valeur"]) + suffixe, border=True,
              help=f"Au plus haut : {haut['Tranche_experience']} ans, {formater(haut['valeur'])}{suffixe}")
else:
    c3.metric("Au plus bas", "—", border=True, help="Effectif trop faible par tranche d'expérience")


# Vue 1 : la satisfaction selon l'expérience
with st.container(border=True):
    if len(visibles) < 2:
        st.subheader("La satisfaction selon l'expérience")
        st.info("Effectif trop faible pour comparer les tranches d'expérience avec ces filtres.")
    else:
        plus_basse = bas["Tranche_experience"]
        st.subheader(f"La satisfaction est au plus bas vers {plus_basse} ans d'expérience")
        par_experience["couleur"] = ["Plus basse" if t == plus_basse else "Autres" for t in par_experience["Tranche_experience"]]
        par_experience["texte"] = [formater(v) if v == v else "" for v in par_experience["valeur"]]
        fig = px.bar(
            par_experience,
            x="Tranche_experience",
            y="valeur",
            text="texte",
            color="couleur",
            custom_data=["repondants"],
            color_discrete_map={"Plus basse": ACCENT, "Autres": GRIS},
            category_orders={"Tranche_experience": TRANCHES_EXPERIENCE},
            labels={"Tranche_experience": "Années d'expérience", "valeur": indicateur},
        )
        fig.update_traces(hovertemplate=survol)
        fig.update_layout(showlegend=False)
        # les barres partent de 0 : un axe coupé grossirait des écarts d'un demi-point
        fig.update_yaxes(**echelle)
        # l'annotation sur le point important
        fig.add_annotation(x=plus_basse, y=bas["valeur"], yshift=30, showarrow=False, text="le plus bas")
        st.plotly_chart(mise_en_forme(fig, 340), width="stretch")
        utilises = avec_note[avec_note["Tranche_experience"].isin(visibles["Tranche_experience"])]
        st.caption(legende_population(utilises, qui, 2026))
        masquees = par_experience.loc[par_experience["valeur"].isna(), "Tranche_experience"].tolist()
        st.caption(
            f"En couleur : la tranche la plus basse. Écart entre la plus haute et la plus basse : "
            f"{formater(haut['valeur'] - bas['valeur'])}{' point' if colonne == 'moyenne' else ''}."
            + (f" Moins de {SEUIL} répondants, non affiché : {', '.join(masquees)} ans." if masquees else "")
        )


# Vues 2 et 3, côte à côte : les secteurs et la comparaison avec 2025
gauche, droite = st.columns(2)

with gauche.container(border=True):
    par_secteur = satisfaction_par_secteur(filtre)
    par_secteur = par_secteur[par_secteur["Secteur"].isin(secteurs)].copy()
    par_secteur["valeur"] = par_secteur[colonne].where(par_secteur["repondants"] >= SEUIL)
    globale = satisfaction_globale_par_secteur(filtre)
    globale = globale[globale["Secteur"].isin(secteurs) & (globale["repondants"] >= SEUIL)]

    if par_secteur["valeur"].notna().sum() == 0:
        st.subheader("La satisfaction selon le secteur")
        st.info("Effectif trop faible pour comparer les secteurs avec ces filtres.")
    else:
        if len(globale) >= 2:
            s_bas = globale.loc[globale[colonne].idxmin()]
            s_haut = globale.loc[globale[colonne].idxmax()]
            st.subheader(
                f"La satisfaction est la plus basse {DANS_LE_SECTEUR[s_bas['Secteur']]} : "
                f"{formater(s_bas[colonne])}{suffixe}, contre {formater(s_haut[colonne])} "
                f"{DANS_LE_SECTEUR[s_haut['Secteur']]}"
            )
        else:
            st.subheader("La satisfaction selon le secteur")
        par_secteur["texte"] = [formater(v) if v == v else "" for v in par_secteur["valeur"]]
        fig = px.bar(
            par_secteur,
            x="Tranche_experience",
            y="valeur",
            color="Secteur",
            barmode="group",
            text="texte",
            custom_data=["repondants"],
            color_discrete_map=COULEURS_SECTEURS,
            category_orders={"Tranche_experience": TRANCHES_EXPERIENCE, "Secteur": SECTEURS_DEFAUT},
            labels={"Tranche_experience": "Années d'expérience", "valeur": indicateur},
        )
        fig.update_traces(hovertemplate="%{fullData.name}<br>" + survol, textfont_size=10)
        fig.update_yaxes(**echelle)
        # l'annotation sur le point important : la tranche où l'ESN est au plus bas
        esn = par_secteur[(par_secteur["Secteur"] == "ESN") & par_secteur["valeur"].notna()]
        if not esn.empty and len(secteurs) > 1:
            creux = esn.loc[esn["valeur"].idxmin(), "Tranche_experience"]
            sommet = par_secteur.loc[par_secteur["Tranche_experience"] == creux, "valeur"].max()
            fig.add_annotation(x=creux, y=sommet, yshift=34, showarrow=False, text="ESN au plus bas")
        st.plotly_chart(mise_en_forme(fig, 420), width="stretch")
        st.caption(legende_population(avec_note, qui, 2026))
        st.caption(f"Groupes de moins de {SEUIL} répondants masqués, souvent en ESN avant 4 ans. "
                   "Titre calculé tous âges confondus.")

with droite.container(border=True):
    # comparaison avec 2025, tous secteurs : la catégorie ESN n'existe pas en 2025
    d2025 = donnees_2025()
    filtre_2025 = d2025[d2025["Zone"].isin(zones)]
    filtre_2026_tous = df[df["Zone"].isin(zones)]
    comparaison = comparaison_2025(filtre_2026_tous, filtre_2025)
    comparaison = comparaison[comparaison["repondants"] >= SEUIL].copy()
    ecarts = comparaison.pivot(index="Tranche_experience", columns="Annee", values=colonne).dropna()

    if ecarts.empty or len(ecarts.columns) < 2:
        st.subheader("Comparaison avec 2025")
        st.info("Effectif trop faible pour comparer 2025 et 2026 avec ces filtres.")
    else:
        ecarts["baisse"] = ecarts[2025] - ecarts[2026]
        plus_forte = ecarts["baisse"].idxmax()
        if ecarts["baisse"].max() > 0:
            st.subheader(f"Par rapport à 2025, c'est vers {plus_forte} ans que la satisfaction a le plus baissé")
        else:
            st.subheader("Par rapport à 2025, la satisfaction n'a baissé dans aucune tranche")
        comparaison = comparaison[comparaison["Tranche_experience"].isin(ecarts.index)]
        comparaison["Année"] = comparaison["Annee"].astype(str)
        comparaison["texte"] = comparaison[colonne].map(formater)
        fig = px.bar(
            comparaison,
            x="Tranche_experience",
            y=colonne,
            color="Année",
            barmode="group",
            text="texte",
            custom_data=["repondants"],
            color_discrete_map={"2025": GRIS, "2026": ACCENT},
            category_orders={"Tranche_experience": TRANCHES_EXPERIENCE, "Année": ["2025", "2026"]},
            labels={"Tranche_experience": "Années d'expérience", colonne: indicateur},
        )
        fig.update_traces(hovertemplate="%{fullData.name}<br>" + survol, textfont_size=10)
        fig.update_yaxes(**echelle)
        # l'annotation sur le point important : la tranche qui a le plus baissé
        if ecarts["baisse"].max() > 0:
            fig.add_annotation(x=plus_forte, y=ecarts.loc[plus_forte, [2025, 2026]].max(), yshift=34,
                               showarrow=False, text="plus forte baisse")
        st.plotly_chart(mise_en_forme(fig, 420), width="stretch")
        st.caption(
            legende_population(filtre_2025[filtre_2025["JobSat"].notna()], f"Développeurs en emploi ({texte_zones(zones)})", 2025)
            + " | "
            + legende_population(filtre_2026_tous[filtre_2026_tous["JobSat"].notna()], "Même population", 2026)
        )
        st.caption("Tous secteurs : la catégorie ESN n'existe pas en 2025.")


# Ce que la DRH doit retenir, calculé sur la sélection
with st.container(border=True):
    st.markdown("#### :material/lightbulb: À retenir pour la DRH")
    lignes = []
    if len(visibles) >= 2:
        lignes.append(
            f"- **La satisfaction est au plus bas vers {bas['Tranche_experience']} ans d'expérience** "
            f"({formater(bas['valeur'])}{suffixe}) et la plus haute chez les {haut['Tranche_experience']} ans "
            f"({formater(haut['valeur'])}{suffixe})."
        )
    moyennes = par_experience.loc[par_experience["repondants"] >= SEUIL, "moyenne"]
    if len(moyennes) >= 2 and moyennes.max() - moyennes.min() < 1:
        lignes.append(
            f"- **Les écarts restent modestes** ({virgule(moyennes.max() - moyennes.min())} point sur 10 au plus) : "
            "la satisfaction seule ne dit pas où agir. Le sentiment de stagnation (axe 2) et ce qui gêne "
            "au travail (axe 3) sont plus parlants."
        )
    lignes.append("- C'est un signal qui précède souvent un départ, pas une mesure des départs.")
    st.markdown("\n".join(lignes))

# Méthode et limites
with st.expander("Méthode et limites"):
    st.markdown(
        f"- **Question :** `JobSat`, la satisfaction dans son emploi actuel, de 0 à 10. "
        f"« Très satisfait » : une note de {SEUIL_TRES_SATISFAIT} ou plus.\n"
        f"- **Seuil :** aucun chiffre n'est affiché pour un groupe de moins de {SEUIL} répondants.\n"
        "- **2025 :** population définie d'après `HARMONISATION.md` (MainBranch en 2025, CodeMain en 2026), "
        "la correspondance n'est pas parfaite. Comparaison tous secteurs, car la catégorie ESN n'existe pas en 2025.\n"
        "- **Limites :** les répondants sont des volontaires, non représentatifs de tous les développeurs. "
        "On compare des personnes différentes à chaque tranche, pas le parcours d'une même personne. "
        "L'enquête ne mesure pas les départs."
    )
