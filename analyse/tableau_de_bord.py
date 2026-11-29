# tableau_de_bord.py
# Les calculs du tableau de bord principal (app.py).
# Pas de Streamlit dans ce fichier, juste pandas.

import pandas as pd

# même règle que l'axe 2 et l'axe 4 : en stagnation = toute réponse sauf celle-ci
PAS_DE_STAGNATION = "I do not feel complacent"


def reponses_satisfaction(df):
    # les personnes qui ont donné une note de satisfaction valide, de 0 à 10
    notes = pd.to_numeric(df["JobSat"], errors="coerce")
    valides = df[notes.between(0, 10)].copy()
    valides["JobSat"] = notes[notes.between(0, 10)]
    return valides


def reponses_stagnation(df):
    # les personnes qui ont répondu à la question sur la stagnation,
    # avec une colonne stagnation : True si elles se sentent en stagnation
    reponse = df["JobSatComplacent"]
    repondu = df[reponse.notna() & reponse.astype(str).str.strip().ne("")].copy()
    repondu["stagnation"] = repondu["JobSatComplacent"].ne(PAS_DE_STAGNATION)
    return repondu


def moyenne_par_experience(df, colonne):
    # la moyenne de colonne et le nombre de répondants, pour chaque tranche d'expérience
    # (la moyenne d'une colonne True / False donne une part)
    source = df.dropna(subset=["Tranche_experience"])
    return (
        source.groupby("Tranche_experience", observed=True, sort=True)[colonne]
        .agg(valeur="mean", repondants="size")
        .reset_index()
    )
