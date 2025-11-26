# Wikipedia Mapper

Système de cartographie de Wikipedia utilisant des bots parallèles pour explorer les liens entre pages, avec recherche du chemin le plus court entre deux articles.

## Installation

```bash
cd wikipedia-mapper
pip install -r requirements.txt
```

## Utilisation

### 1. Crawler Wikipedia

Explore Wikipedia et enregistre les liens entre les pages.

```bash
# Depuis une page spécifique
python3 wiki_mapper.py --start "France" --max-pages 100

# Depuis une page aléatoire
python3 wiki_mapper.py --max-pages 50

# Avec plus de bots (attention au rate limiting)
python3 wiki_mapper.py --start "Python_(langage)" --max-pages 200 --bots 5 --delay 1.5
```

#### Options du crawler

| Option            | Description                   | Défaut          |
| ----------------- | ----------------------------- | --------------- |
| `--start, -s`     | Page de départ (URL ou titre) | Page aléatoire  |
| `--max-pages, -m` | Nombre max de pages           | 50              |
| `--bots, -b`      | Nombre de bots parallèles     | 3               |
| `--delay, -d`     | Délai entre requêtes (sec)    | 1.0             |
| `--output, -o`    | Fichier de sortie             | wiki_graph.json |

### 2. Pathfinder - Trouver le chemin entre deux pages

Trouve le chemin le plus court (en nombre de clics) entre deux pages Wikipedia indexées.

```bash
# Avec arguments
python3 pathfinder.py --start "France" --end "Japon"

# Mode interactif (avec recherche fuzzy)
python3 pathfinder.py

# Lister toutes les pages indexées
python3 pathfinder.py --list

# Utiliser un autre graphe
python3 pathfinder.py --graph mon_graphe.json --start "Bière" --end "Philosophie"
```

#### Options du pathfinder

| Option        | Description               | Défaut          |
| ------------- | ------------------------- | --------------- |
| `--graph, -g` | Fichier du graphe         | wiki_graph.json |
| `--start, -s` | Page de départ            | (interactif)    |
| `--end, -e`   | Page d'arrivée            | (interactif)    |
| `--list, -l`  | Lister les pages indexées | -               |

#### Exemple de sortie

```
============================================================
WIKIPEDIA PATHFINDER
============================================================

Départ: Ballet
Arrivée: Japon

Recherche du chemin: Ballet → Japon...

============================================================
  CHEMIN TROUVÉ (2 clics)
============================================================

  🚀 DÉPART: Ballet
       ↓
  1.: Molière
       ↓
  🎯 ARRIVÉE: Japon

============================================================
```

### 3. Visualisation

#### Terminal (matplotlib)

```bash
python3 visualize.py wiki_graph_viz.json

# Sauvegarder en image
python3 visualize.py wiki_graph_viz.json --output graph.png

# Avec un autre layout
python3 visualize.py wiki_graph_viz.json --layout kamada_kawai

# Stats uniquement
python3 visualize.py wiki_graph_viz.json --stats
```

#### Web (interactif avec D3.js)

Ouvrir `visualize.html` dans un navigateur et glisser-déposer le fichier `wiki_graph_viz.json`.

Fonctionnalités :

- Zoom et navigation
- Recherche de pages
- Affichage des connexions au survol
- Clic pour ouvrir la page Wikipedia

## Fichiers générés

| Fichier               | Description                                          |
| --------------------- | ---------------------------------------------------- |
| `wiki_graph.json`     | Données complètes du graphe (pages + tous les liens) |
| `wiki_graph_viz.json` | Format optimisé pour visualisation D3.js             |

## Structure du projet

```
wikipedia-mapper/
├── wiki_mapper.py     # Crawler principal (bots parallèles)
├── pathfinder.py      # Recherche de chemin (BFS)
├── visualize.py       # Visualisation matplotlib
├── visualize.html     # Visualisation web interactive
├── requirements.txt   # Dépendances Python
└── README.md
```

## Exemple complet

```bash
# 1. Explorer 500 pages depuis "France"
python3 wiki_mapper.py --start "France" --max-pages 500 --bots 5

# 2. Trouver le chemin entre deux pages
python3 pathfinder.py --start "Bière" --end "Philosophie moderne"

# 3. Visualiser le graphe
open visualize.html  # puis glisser wiki_graph_viz.json
```

## Notes techniques

- **Rate limiting** : délai configurable entre requêtes (défaut: 1 sec)
- **User-Agent** : identifiable pour respecter les bonnes pratiques Wikipedia
- **Exclusions** : pages spéciales ignorées (Fichier:, Catégorie:, Aide:, etc.)
- **Algorithme** : BFS (Breadth-First Search) pour le chemin le plus court
- **Recherche fuzzy** : trouve les pages même avec une orthographe approximative
