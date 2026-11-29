# Garder ses développeurs : ce que dit l'enquête Stack Overflow 2026

## Le commanditaire

La DRH d'une ESN lyonnaise de 3 000 personnes, qui perd trop de développeurs après 2 ans.
Sa décision : où investir en priorité pour les garder (formation, organisation des missions, télétravail, charge de travail).

## Lancer l'application

Il faut Python 3.10 ou plus récent.

Sur macOS ou Linux :

    git clone https://github.com/Amineelantari/projet-datavis-so2026.git
    cd projet-datavis-so2026
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    streamlit run app.py

Sur Windows (PowerShell) :

    git clone https://github.com/Amineelantari/projet-datavis-so2026.git
    cd projet-datavis-so2026
    py -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    streamlit run app.py

Les données ne sont pas dans le dépôt : elles sont téléchargées automatiquement dans `data/` au premier lancement, depuis l'archive officielle de Stack Overflow (environ 120 Mo pour 2026, puis 140 Mo pour 2025 à l'ouverture des pages qui comparent avec 2025).

## L'application

- **Le tableau de bord** (`app.py`) porte le message pour la DRH, trois chiffres clés et deux figures. Les filtres communs, zone et secteur, sont dans la barre latérale et s'appliquent à toutes les pages.
- **Cinq pages**, une par axe, dans le menu de gauche : chacune a ses propres filtres, deux ou trois vues et ce que la DRH doit retenir.
- Sous chaque figure : qui, quelle année, combien de répondants. Les répondants sont des volontaires : aucune part ne représente tous les développeurs.
- L'architecture est décrite dans [ARCHITECTURE.md](ARCHITECTURE.md), la correspondance entre 2025 et 2026 dans [HARMONISATION.md](HARMONISATION.md).

## Les axes

| Axe | Responsable | Branche |
|---|---|---|
| 1. La satisfaction au fil de la carrière | Amine | `axe-1` |
| 2. Le sentiment de stagnation | Saad | `axe-2_saad` |
| 3. Ce qui aide et ce qui gêne | Toli | `axe-3` |
| 4. Évoluer : le rôle et la formation | Gaetan | `axe-4` |
| 5. Télétravail et organisation | Paul | `axe-5` |

## Pour le groupe

Tout est expliqué dans [ORGANISATION.md](ORGANISATION.md) : le rôle de chacun, les axes, les branches et les règles.

## Données

Stack Overflow Developer Survey 2026 (et 2025 pour les comparaisons). Les répondants sont des volontaires : les résultats ne représentent pas tous les développeurs.
