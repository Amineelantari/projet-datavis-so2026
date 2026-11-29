"""Page Streamlit de l'axe 5."""
import pandas as pd
import plotly.express as px
import streamlit as st
from analyse.chargement import charger
from analyse.population import preparer
from analyse.affichage import GRIS, ACCENT, SEUIL, legende_population
from analyse.axe_5 import (MODES, BUDGETS, TAILLES, taille_entreprise, population_2025,
    satisfaction_par_mode, satisfaction_par_budget, modes_2025_2026)

st.set_page_config(page_title='Télétravail et organisation', layout='wide')
st.title('Télétravail et organisation')
st.write('Le mode de travail et le contexte de l’équipe sont-ils associés à la satisfaction ?')

@st.cache_data
def donnees_2026():
    return preparer(charger(2026))

@st.cache_data
def donnees_2025():
    # population 2025 définie comme en 2026, d'après HARMONISATION.md (analyse/axe_5.py)
    return population_2025(charger(2025))

secteurs_tous = ['ESN', 'Éditeur de logiciels', 'Autre secteur']
zones = st.session_state.get('zones', ['France', 'Pays frontaliers'])
secteurs = st.session_state.get('secteurs', secteurs_tous)

# Le filtre propre à l'axe, et le rappel des filtres communs
with st.container(border=True):
    taille = st.segmented_control('Taille d’entreprise', ['Toutes'] + TAILLES, default='Toutes',
                                  required=True, key='axe5_taille')
    st.caption('Filtres communs, à changer sur le tableau de bord · Zones : ' + (', '.join(zones) or 'aucune') +
               ' · Secteurs : ' + (', '.join(secteurs) or 'aucun'))

if not zones or not secteurs:
    st.info('Choisissez au moins une zone et un secteur sur le tableau de bord.')
    st.stop()

def filtrer_taille(df):
    return df if taille == 'Toutes' else df[taille_entreprise(df).eq(taille).fillna(False)]

base = donnees_2026()
df = filtrer_taille(base[base['Zone'].isin(zones) & base['Secteur'].isin(secteurs)]).copy()
qui = 'Développeurs en emploi · ' + ', '.join(zones) + ' · ' + ', '.join(secteurs) + ' · Taille : ' + taille


def nombre(v):
    return f'{v:.2f}'.replace('.', ',')


def court(v):
    return f'{v:.1f}'.replace('.', ',')


def vue_satisfaction(stats, colonne, traductions, nom, accents=()):
    """Une vue en barres horizontales ; renvoie (écart, plus haut, plus bas) ou None."""
    visibles = stats[stats['repondants'] >= SEUIL].sort_values('satisfaction').copy()
    if visibles.empty:
        st.subheader(nom)
        st.info('Effectif trop faible')
        return None
    bas, haut = visibles.iloc[0], visibles.iloc[-1]
    ecart = haut['satisfaction'] - bas['satisfaction'] if len(visibles) >= 2 else None
    st.subheader(f"{nom} : {haut['categorie']} atteint {court(haut['satisfaction'])} / 10" +
                 (f", contre {court(bas['satisfaction'])} pour {bas['categorie']}" if ecart is not None else ''))
    visibles['etiquette'] = visibles['satisfaction'].map(lambda x: court(x) + ' / 10')
    fig = px.bar(visibles, x='satisfaction', y='categorie', orientation='h', text='etiquette',
                 custom_data=['repondants'])
    couleurs = [ACCENT if c in accents else GRIS for c in visibles['categorie']] if accents else \
               [ACCENT if c == haut['categorie'] else GRIS for c in visibles['categorie']]
    fig.update_traces(marker_color=couleurs, textposition='outside', cliponaxis=False,
                      hovertemplate='%{y}<br>%{text}<br>%{customdata[0]} répondants<extra></extra>')
    # pas de fond ni de couleur de texte imposés : le graphique suit le thème clair ou sombre
    fig.update_layout(xaxis=dict(range=[0, 12.5], visible=False), yaxis_title=None, height=300,
                      plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)',
                      margin=dict(l=10, r=40, t=10, b=10))
    # l'annotation sur le point important : le groupe le plus satisfait
    fig.add_annotation(x=haut['satisfaction'], y=haut['categorie'], xshift=48, xanchor='left',
                       showarrow=False, text='le plus satisfait')
    st.plotly_chart(fig, width='stretch')
    notes = pd.to_numeric(df['JobSat'], errors='coerce')
    valides = df[notes.between(0, 10) & df[colonne].map(traductions).isin(visibles['categorie'])]
    st.caption(legende_population(valides, qui, 2026))
    st.caption(f'Satisfaction de 0 à 10. Catégories de moins de {SEUIL} réponses valides non affichées.' +
               (f' Écart maximal : {nombre(ecart)} point.' if ecart is not None else ''))
    return ecart, haut, bas


gauche, droite = st.columns(2)
with gauche.container(border=True):
    em = vue_satisfaction(satisfaction_par_mode(df), 'WorkSetting', MODES, 'Mode de travail')
with droite.container(border=True):
    eb = vue_satisfaction(satisfaction_par_budget(df), 'TechBudget', BUDGETS, 'Budget de l’équipe', ('Baissé', 'Augmenté'))

with st.container(border=True):
    if set(secteurs) != set(secteurs_tous):
        st.subheader('Évolution des modes de travail : 2025–2026')
        st.info('La comparaison 2025–2026 est disponible uniquement tous secteurs confondus : les catégories de secteur ont changé.')
    else:
        base25 = donnees_2025()
        df25 = filtrer_taille(base25[base25['Zone'].isin(zones)])
        stats = modes_2025_2026(df, df25)
        # On ne compare que les modes ayant au moins 50 réponses dans les deux années.
        communs = stats[stats['repondants'] >= SEUIL].groupby('mode')['annee'].nunique()
        visibles = stats[stats['mode'].isin(communs[communs == 2].index)].copy()
        if visibles.empty:
            st.subheader('Évolution des modes de travail : 2025–2026')
            st.info('Effectif trop faible pour comparer les deux années.')
        else:
            pivot = visibles.pivot(index='mode', columns='annee', values='part')
            ecarts = pivot['2026'] - pivot['2025']
            mode = ecarts.abs().idxmax()
            st.subheader(f'Entre 2025 et 2026, la plus forte variation concerne « {mode} » : '
                         f'{ecarts.loc[mode]:+.1f} points'.replace('.', ','))
            visibles['etiquette'] = visibles['part'].map(lambda x: f'{x:.0f} %')
            fig = px.bar(visibles, x='mode', y='part', color='annee', barmode='group', text='etiquette',
                         custom_data=['repondants'], color_discrete_map={'2025': GRIS, '2026': ACCENT},
                         category_orders={'mode': list(MODES.values()), 'annee': ['2025', '2026']},
                         labels={'mode': 'Mode de travail', 'part': 'Part (%)', 'annee': 'Année'})
            fig.update_traces(textposition='outside', cliponaxis=False,
                              hovertemplate='%{x}<br>%{fullData.name} : %{text}<br>%{customdata[0]} répondants<extra></extra>')
            # l'annotation sur le point important : le mode qui a le plus changé
            haut_mode = visibles.loc[visibles['mode'] == mode, 'part'].max()
            fig.add_annotation(x=mode, y=haut_mode, yshift=34, showarrow=False, text='plus forte variation')
            fig.update_layout(plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', height=340,
                              yaxis=dict(range=[0, visibles['part'].max() * 1.3], visible=False),
                              xaxis_title=None, margin=dict(t=30, b=10, l=10, r=10),
                              legend=dict(title=None, orientation='h', y=1.12))
            st.plotly_chart(fig, width='stretch')
            for annee, source in [(2025, df25), (2026, df)]:
                st.caption(legende_population(source[source['WorkSetting'].isin(MODES)], qui + ' · Dénominateur des parts', annee))
            st.caption('Parts calculées sur toutes les réponses valides de chaque année. Modes affichés : au moins 50 réponses chaque année.')

# Ce que la DRH doit retenir, calculé sur la sélection
with st.container(border=True):
    st.markdown('#### :material/lightbulb: À retenir pour la DRH')
    lignes = []
    ecart_mode = em[0] if em is not None else None
    ecart_budget = eb[0] if eb is not None else None
    if ecart_mode is not None:
        debut = ('- **Le mode de travail change peu la satisfaction**' if ecart_mode < 0.5
                 else '- **Selon le mode de travail, la satisfaction varie**')
        lignes.append(f"{debut} : {nombre(ecart_mode)} point d’écart au plus, de {court(em[2]['satisfaction'])} "
                      f"({em[2]['categorie']}) à {court(em[1]['satisfaction'])} ({em[1]['categorie']}).")
    if ecart_budget is not None:
        lignes.append(f"- **Selon le budget de l’équipe** : {court(eb[1]['satisfaction'])} / 10 quand il est "
                      f"{eb[1]['categorie'].lower()}, contre {court(eb[2]['satisfaction'])} quand il est "
                      f"{eb[2]['categorie'].lower()} ({nombre(ecart_budget)} point d’écart).")
    if ecart_mode is not None and ecart_budget is not None:
        if ecart_budget > ecart_mode:
            lignes.append('- **Le budget compte plus que le mode de travail** : changer la politique de télétravail '
                          'n’est pas le premier levier, les moyens donnés aux équipes et l’organisation des missions '
                          '(axe 3) pèsent davantage.')
        else:
            lignes.append('- **Ici, le mode de travail compte autant ou plus que le budget** : à regarder avec '
                          'l’organisation des missions (axe 3) avant de changer la politique de télétravail.')
    lignes.append('- Lien observé, pas une cause : l’enquête ne mesure pas les départs.')
    st.markdown('\n'.join(lignes))

with st.expander('Méthode et limites'):
    st.markdown(
        '- **Questions :** `WorkSetting` (mode de travail), `TechBudget` (évolution du budget de l’équipe, '
        '2026 seulement), `OrgSize` (taille d’entreprise, regroupée en 3 tailles).\n'
        f'- **Seuil :** aucun chiffre n’est affiché pour un groupe de moins de {SEUIL} répondants.\n'
        '- **2025 :** `RemoteWork` en 2025 devient `WorkSetting` en 2026 (`HARMONISATION.md`). La population 2025 '
        'est définie avec MainBranch, celle de 2026 avec CodeMain : la correspondance est imparfaite.\n'
        '- **Limites :** les répondants des deux questions peuvent être différents ; volontaires, non représentatifs. '
        'L’enquête ne prouve pas une causalité et ne mesure pas les départs.'
    )
