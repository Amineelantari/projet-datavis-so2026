# 2_Stagnation.py
# Axe 2 : le sentiment de stagnation (Saad).
# L'affichage avec Streamlit ; les calculs sont dans analyse/axe_2.py.

import plotly.express as px
import streamlit as st

from analyse.affichage import ACCENT, GRIS, SEUIL, assez_de_reponses, legende_population
from analyse.axe_2 import (
    ORDRE_SECTEURS,
    causes_par_secteur,
    causes_stagnation,
    part_stagnation_par_experience,
    reponses_stagnation,
)
from analyse.chargement import charger
from analyse.population import TRANCHES_EXPERIENCE, preparer

# valeurs par défaut des filtres communs (si la page est ouverte avant le tableau de bord)
ZONES_DEFAUT = ["France", "Pays frontaliers"]
SECTEURS_DEFAUT = ["ESN", "Éditeur de logiciels", "Autre secteur"]

# vue 3 : l'ESN (le secteur de la DRH) en couleur, les autres secteurs en deux gris
COULEURS_SECTEURS = {"ESN": ACCENT, "Éditeur de logiciels": "#8C8C8C", "Autre secteur": GRIS}

PAS_D_EVOLUTION = "Pas de perspective d'évolution"

# les causes dans une phrase, avec leur article
DANS_UNE_PHRASE = {
    "Épuisement": "l'épuisement",
    "Incertitude économique": "l'incertitude économique",
    "L'IA fait les tâches intéressantes": "l'IA qui fait les tâches intéressantes",
    "Pas de perspective d'évolution": "le manque de perspective d'évolution",
    "Autre": "une autre cause",
}


@st.cache_data
def donnees():
    # chargé une seule fois, puis gardé en mémoire
    return preparer(charger(2026))


def pourcent(part, decimales=0):
    # 0.678 -> « 68 % » ; avec decimales=1 -> « 67,8 % »
    return f"{part * 100:.{decimales}f} %".replace(".", ",")


def format_entier(valeur):
    # 3376 -> « 3 376 »
    return f"{valeur:,}".replace(",", " ")


def texte_zones(zones):
    # ["France", "Pays frontaliers"] -> « France et pays frontaliers »
    noms = [z if z == "France" else z[0].lower() + z[1:] for z in zones]
    return " et ".join(noms) if len(noms) <= 2 else ", ".join(noms[:-1]) + " et " + noms[-1]


def rang(n):
    # 1 -> « 1ʳᵉ », 4 -> « 4ᵉ »
    return "1ʳᵉ" if n == 1 else f"{n}ᵉ"


def mise_en_forme(fig, hauteur=None):
    # pas de décor : les valeurs sont écrites sur les barres, pas d'axe des valeurs ni de grille
    # pas de couleur de texte imposée : Streamlit prend celle du thème, clair ou sombre
    fig.update_xaxes(visible=False)
    fig.update_yaxes(title=None)
    fig.update_traces(textposition="outside", cliponaxis=False)
    # marge à droite pour que l'étiquette de la plus longue barre ne soit pas coupée
    fig.update_layout(margin={"t": 10, "b": 0, "l": 0, "r": 50}, height=hauteur)
    return fig


# même mise en page large que le tableau de bord et les autres axes
st.set_page_config(page_title="Le sentiment de stagnation", layout="wide")

# Les filtres communs, choisis sur le tableau de bord (app.py)
zones = st.session_state.get("zones", ZONES_DEFAUT)
secteurs = st.session_state.get("secteurs", SECTEURS_DEFAUT)

# --- En-tête ---
st.title("Le sentiment de stagnation")
st.write("Qui se sent stagner, à quel moment de la carrière, et pourquoi ?")

# --- Filtre propre à l'axe : une tranche d'expérience, gardée si on change de page ---
with st.container(border=True):
    tranche = st.segmented_control(
        "Tranche d'expérience (en années)",
        ["Toutes"] + TRANCHES_EXPERIENCE,
        default="Toutes",
        required=True,
        key="axe2_tranche",
        persist_state="session",
    )
    st.caption(
        f"Filtres communs, à changer sur le tableau de bord · Zones : {texte_zones(zones) or 'aucune'} · "
        f"Secteurs : {', '.join(secteurs) or 'aucun'}"
    )

if not zones or not secteurs:
    st.info("Choisissez au moins une zone et un secteur sur le tableau de bord.")
    st.stop()

df = donnees()
filtre = df[df["Zone"].isin(zones) & df["Secteur"].isin(secteurs)]
dans_tranche = filtre if tranche == "Toutes" else filtre[filtre["Tranche_experience"] == tranche]
# pour les titres (« chez les 2-3 ans d'expérience ») et les légendes (« , 2-3 ans d'expérience »)
precision = "" if tranche == "Toutes" else f" chez les {tranche} ans d'expérience"
precision_legende = "" if tranche == "Toutes" else f", {tranche} ans d'expérience"
qui = f"Développeurs en emploi ({texte_zones(zones)}) ayant répondu à la question"
qui_stagnation = f"Développeurs en emploi ({texte_zones(zones)}) qui se sentent en stagnation"

# --- Les calculs (analyse/axe_2.py) ---
reponses = reponses_stagnation(filtre)  # toutes tranches : vue 1 et message pour la DRH
reponses_tranche = reponses_stagnation(dans_tranche)  # la tranche choisie : chiffres clés, vues 2 et 3
en_stagnation = reponses_tranche[reponses_tranche["En_stagnation"]]
causes = causes_stagnation(dans_tranche)
taux = len(reponses_tranche) / len(dans_tranche) if len(dans_tranche) else 0

if not assez_de_reponses(reponses_tranche):
    st.info(f"Effectif trop faible{precision} : moins de {SEUIL} personnes ont répondu à la question.")
    st.stop()

# --- Chiffres clés, pour la tranche choisie ---
st.badge(
    f"{format_entier(len(reponses_tranche))} répondants à la question{precision}",
    icon=":material/group:", color="gray",
)
c1, c2, c3, c4 = st.columns(4)
c1.metric(
    "Se sentent en stagnation", pourcent(reponses_tranche["En_stagnation"].mean(), 1),
    help="Toutes les réponses sauf « Pas de sentiment de stagnation » : même règle que le tableau de bord et l'axe 4",
    border=True,
)
c2.metric(
    "Ont répondu à la question", pourcent(taux, 1),
    help=f"{format_entier(len(reponses_tranche))} personnes sur {format_entier(len(dans_tranche))}",
    border=True,
)
if assez_de_reponses(en_stagnation):
    c3.metric(
        f"Première cause : {causes.iloc[0]['Cause']}", pourcent(causes.iloc[0]["part"], 1),
        help="Part des personnes en stagnation qui donnent cette cause", border=True,
    )
    evolution = causes[causes["Cause"] == PAS_D_EVOLUTION]
    if evolution.empty:
        c4.metric("Pas d'évolution", "—", help="Personne ne donne cette cause", border=True)
    else:
        c4.metric(
            f"Pas d'évolution : {rang(evolution.index[0] + 1)} cause",
            pourcent(evolution["part"].iloc[0], 1),
            help=f"Pas de perspective d'évolution : {rang(evolution.index[0] + 1)} cause sur {len(causes)}. "
                 "Part des personnes en stagnation qui donnent cette cause",
            border=True,
        )
else:
    c3.metric("Première cause", "—", help="Effectif trop faible", border=True)
    c4.metric("Pas d'évolution", "—", help="Effectif trop faible", border=True)

# --- La limite de la question, à toujours afficher ---
st.warning(
    f"Seules {format_entier(len(reponses_tranche))} personnes sur {format_entier(len(dans_tranche))} "
    f"({pourcent(taux)}) ont répondu à cette question{precision}. Ceux qui se sentent bloqués ont peut-être "
    "plus répondu que les autres : la part en stagnation est peut-être surestimée. "
    "Question nouvelle en 2026 : pas de comparaison avec 2025.",
    title="Moins de la moitié des répondants ont répondu" if taux < 0.5 else "Une partie des personnes n'a pas répondu",
    icon=":material/warning:",
)

# --- Vue 1 : la part en stagnation selon l'expérience (toutes les tranches) ---
par_experience = part_stagnation_par_experience(filtre)
# sous le seuil, on n'affiche pas de chiffre
assez = par_experience["repondants"] >= SEUIL
par_experience["part_affichee"] = par_experience["part"].where(assez)

with st.container(border=True):
    if not assez.any():
        st.subheader("Le sentiment de stagnation selon l'expérience")
        st.info(f"Effectif trop faible : moins de {SEUIL} répondants dans chaque tranche avec ces filtres.")
    else:
        visibles = par_experience[assez]
        haut = visibles.loc[visibles["part"].idxmax()]
        masquees = par_experience.loc[~assez, "Tranche_experience"].tolist()
        # si des tranches sont cachées, le titre ne parle que de celles qu'on voit
        debut = "Parmi les tranches assez nombreuses, le" if masquees else "Le"
        st.subheader(
            f"{debut} sentiment de stagnation culmine chez les {haut['Tranche_experience']} ans "
            f"d'expérience : {pourcent(haut['part'])} des répondants"
        )

        # la tranche choisie en couleur (ou la plus haute si « Toutes »), le reste en gris
        en_couleur = haut["Tranche_experience"] if tranche == "Toutes" else tranche
        fig = px.bar(
            par_experience,
            x="Tranche_experience",
            y="part_affichee",
            custom_data=["repondants"],
            labels={"Tranche_experience": "Années d'expérience", "part_affichee": "Part en stagnation"},
        )
        fig.update_traces(
            marker_color=[ACCENT if t == en_couleur else GRIS for t in par_experience["Tranche_experience"]],
            text=[pourcent(p) if ok else "" for p, ok in zip(par_experience["part"], assez)],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{x} ans<br>%{text} en stagnation<br>%{customdata[0]} répondants<extra></extra>",
        )
        fig.update_yaxes(visible=False, range=[0, haut["part"] * 1.25])
        fig.update_xaxes(type="category")
        fig.add_annotation(
            x=haut["Tranche_experience"], y=haut["part"], yshift=32,
            text="le plus haut", showarrow=False,
        )
        fig.update_layout(margin={"t": 40, "b": 0}, height=340)
        st.plotly_chart(
            fig, width="stretch",
            alt=f"Part en stagnation par tranche d'expérience, la plus haute à {haut['Tranche_experience']} ans",
        )
        st.caption(legende_population(reponses, qui, 2026))
        if masquees:
            st.caption(f"Moins de {SEUIL} répondants, chiffre non affiché : {', '.join(masquees)} ans.")

# --- Vues 2 et 3, côte à côte : les causes, puis les causes selon le secteur ---
gauche, droite = st.columns(2)

# Vue 2 : les causes, parmi les personnes en stagnation (de la tranche choisie)
with gauche.container(border=True):
    if not assez_de_reponses(en_stagnation):
        st.subheader("Les causes de stagnation")
        st.info(
            f"Effectif trop faible : {len(en_stagnation)} personnes en stagnation{precision_legende} "
            f"(il en faut au moins {SEUIL})."
        )
    else:
        premiere = causes.iloc[0]
        st.subheader(
            f"{premiere['Cause']} : la première cause de stagnation, citée par "
            f"{pourcent(premiere['part'])} des personnes concernées{precision}"
        )
        fig = px.bar(
            causes, x="part", y="Cause", orientation="h",
            text=[pourcent(p) for p in causes["part"]], custom_data=["nombre"],
        )
        # la première cause en couleur, les autres en gris ; la plus citée en haut
        fig.update_traces(
            marker_color=[ACCENT if c == premiere["Cause"] else GRIS for c in causes["Cause"]],
            hovertemplate="%{y}<br>%{text}<br>%{customdata[0]} personnes<extra></extra>",
        )
        fig.update_yaxes(categoryorder="array", categoryarray=causes["Cause"].tolist()[::-1])
        # l'annotation sur le point important, avec de la place à droite pour l'écrire
        fig.update_xaxes(range=[0, causes["part"].max() * 1.5])
        fig.add_annotation(x=premiere["part"], y=premiere["Cause"], xshift=40, xanchor="left",
                           showarrow=False, text="1ʳᵉ cause")
        st.plotly_chart(
            mise_en_forme(fig, hauteur=420), width="stretch",
            alt=f"Causes de stagnation, la première est {DANS_UNE_PHRASE[premiere['Cause']]}",
        )
        st.caption(legende_population(en_stagnation, qui_stagnation + precision_legende, 2026))
        st.caption("En couleur : la cause la plus citée. Une seule cause par personne.")

# Vue 3 : les causes selon le secteur (de la tranche choisie)
par_secteur = causes_par_secteur(dans_tranche)
# un secteur n'est affiché que s'il a au moins SEUIL personnes en stagnation
secteurs_visibles = [
    s for s in ORDRE_SECTEURS
    if s in par_secteur["Secteur"].astype(str).tolist()
    and par_secteur.loc[par_secteur["Secteur"] == s, "repondants"].iloc[0] >= SEUIL
]
secteurs_caches = [s for s in secteurs if s not in secteurs_visibles]

with droite.container(border=True):
    if len(secteurs_visibles) < 2:
        # il faut au moins deux secteurs assez nombreux pour comparer
        st.subheader("Les causes selon le secteur")
        st.info(
            f"Effectif trop faible pour comparer les secteurs{precision} : il faut au moins deux secteurs "
            f"avec {SEUIL} personnes en stagnation ou plus."
        )
    else:
        a_tracer = par_secteur[par_secteur["Secteur"].isin(secteurs_visibles)].copy()
        a_tracer["Secteur"] = a_tracer["Secteur"].astype(str)
        if "ESN" in secteurs_visibles:
            esn = a_tracer[a_tracer["Secteur"] == "ESN"].iloc[0]
            cause_esn = DANS_UNE_PHRASE[esn["Cause"]]
            # « aussi » seulement si l'ESN a la même première cause que l'ensemble (vue 2)
            if not causes.empty and esn["Cause"] == causes.iloc[0]["Cause"]:
                titre = f"En ESN aussi, la première cause est {cause_esn} ({pourcent(esn['part'])})"
            else:
                titre = f"En ESN, la première cause est {cause_esn} ({pourcent(esn['part'])})"
        else:
            titre = "Les causes de stagnation selon le secteur"
        st.subheader(titre + precision)

        fig = px.bar(
            a_tracer, x="part", y="Cause", color="Secteur", barmode="group", orientation="h",
            text=[pourcent(p) for p in a_tracer["part"]],
            custom_data=["Secteur", "nombre"],
            color_discrete_map=COULEURS_SECTEURS,
            # Plotly dessine le premier secteur en bas du groupe : on inverse pour avoir l'ESN en haut
            category_orders={"Secteur": secteurs_visibles[::-1]},
        )
        fig.update_traces(hovertemplate="%{y}<br>%{customdata[0]} : %{text}<br>%{customdata[1]} personnes<extra></extra>")
        # même ordre des causes que la vue 2
        ordre_causes = causes["Cause"].tolist() if not causes.empty else a_tracer["Cause"].unique().tolist()
        fig.update_yaxes(categoryorder="array", categoryarray=ordre_causes[::-1])
        mise_en_forme(fig, hauteur=420)
        # l'annotation sur le point important : la première cause en ESN
        fig.update_xaxes(range=[0, a_tracer["part"].max() * 1.5])
        if "ESN" in secteurs_visibles:
            plus_long = a_tracer.loc[a_tracer["Cause"] == esn["Cause"], "part"].max()
            fig.add_annotation(x=plus_long, y=esn["Cause"], xshift=40, xanchor="left",
                               showarrow=False, text="1ʳᵉ cause en ESN")
        # la légende garde l'ordre ESN, éditeurs, autres
        fig.update_layout(legend={"title": None, "orientation": "h", "y": -0.05, "traceorder": "reversed"})
        st.plotly_chart(fig, width="stretch", alt="Causes de stagnation selon le secteur, ESN en couleur")
        lignes_visibles = en_stagnation[en_stagnation["Secteur"].isin(secteurs_visibles)]
        st.caption(legende_population(lignes_visibles, qui_stagnation + precision_legende, 2026))
        if secteurs_caches:
            st.caption(f"Moins de {SEUIL} personnes en stagnation, secteur non affiché : {', '.join(secteurs_caches)}.")

# --- Ce que la DRH doit retenir, calculé avec les filtres communs (toutes tranches) ---
toutes_causes = causes_stagnation(filtre)
if assez_de_reponses(reponses) and len(toutes_causes) >= 2 and toutes_causes["repondants"].iloc[0] >= SEUIL:
    premiere, deuxieme = toutes_causes.iloc[0], toutes_causes.iloc[1]
    points = [f"**{pourcent(reponses['En_stagnation'].mean())} des répondants se sentent en stagnation**."]
    # le début de carrière comparé au sommet, sur les tranches assez nombreuses
    if assez.any():
        visibles = par_experience[assez]
        bas, haut = visibles.iloc[0], visibles.loc[visibles["part"].idxmax()]
        if bas["Tranche_experience"] != haut["Tranche_experience"]:
            points[0] += (
                f" La part passe de {pourcent(bas['part'])} chez les {bas['Tranche_experience']} ans "
                f"à {pourcent(haut['part'])} chez les {haut['Tranche_experience']} ans d'expérience."
            )
    evolution = toutes_causes[toutes_causes["Cause"] == PAS_D_EVOLUTION]
    position = evolution.index[0] + 1 if not evolution.empty else None
    phrase = (
        f"**Les premières causes sont {DANS_UNE_PHRASE[premiere['Cause']]} ({pourcent(premiere['part'])}) "
        f"et {DANS_UNE_PHRASE[deuxieme['Cause']]} ({pourcent(deuxieme['part'])})**"
    )
    if position and position > 2:
        phrase += (
            f" ; le manque de perspective d'évolution n'arrive qu'en {rang(position)} position "
            f"({pourcent(evolution['part'].iloc[0])}), ce qui nuance le message de départ."
        )
    points.append(phrase + ("" if phrase.endswith(".") else "."))
    if premiere["Cause"] == "Épuisement" and (position is None or position > 2):
        points.append(
            "Piste d'action : **alléger la charge et mieux organiser les missions** (voir l'axe 3) "
            "compte au moins autant que d'ouvrir des perspectives de carrière (voir l'axe 4)."
        )
    points.append("C'est un signal qui précède souvent un départ, pas une mesure des départs.")
    with st.container(border=True):
        st.markdown("#### :material/lightbulb: À retenir pour la DRH")
        st.markdown("\n".join(f"- {p}" for p in points))

# --- Méthode et limites ---
with st.expander("Méthode et limites"):
    st.markdown(
        "- **Question :** `JobSatComplacent`, une seule réponse par personne : pas de sentiment de stagnation, "
        "ou la cause principale (épuisement, incertitude économique, IA qui fait les tâches intéressantes, "
        "manque de perspective d'évolution, autre).\n"
        "- **En stagnation :** toute réponse sauf « Pas de sentiment de stagnation ». Même règle que le "
        "tableau de bord et l'axe 4.\n"
        "- **Causes :** parts calculées parmi les personnes en stagnation seulement.\n"
        f"- **Seuil :** aucun chiffre n'est affiché pour un groupe de moins de {SEUIL} répondants.\n"
        "- **Limites :** les répondants sont des volontaires, non représentatifs de tous les développeurs. "
        "Moins de la moitié a répondu à cette question. L'enquête ne mesure pas les départs. "
        "Question nouvelle en 2026 : pas de comparaison avec 2025."
    )
