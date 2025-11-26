"""
Wikipedia Pathfinder - Trouve le chemin le plus court entre deux pages Wikipedia
"""

import json
import os
from collections import deque
from typing import Dict, List, Optional, Set, Tuple


def load_graph(filename: str) -> Tuple[Dict[str, Set[str]], Set[str]]:
    """
    Charge le graphe depuis un fichier JSON
    Retourne: (adjacency_list, all_pages)
    """
    with open(filename, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Construire la liste d'adjacence
    adj: Dict[str, Set[str]] = {}
    all_pages: Set[str] = set()
    
    # Ajouter toutes les pages
    for title, page_data in data.get("pages", {}).items():
        all_pages.add(title)
        adj[title] = set(page_data.get("links", []))
    
    return adj, all_pages


def find_shortest_path(adj: Dict[str, Set[str]], start: str, end: str, 
                       indexed_pages: Set[str]) -> Optional[List[str]]:
    """
    Trouve le chemin le plus court entre deux pages avec BFS
    Ne considère que les pages indexées comme destinations intermédiaires
    """
    if start == end:
        return [start]
    
    if start not in adj:
        return None
    
    # BFS
    queue = deque([(start, [start])])
    visited = {start}
    
    while queue:
        current, path = queue.popleft()
        
        # Parcourir les voisins
        for neighbor in adj.get(current, set()):
            if neighbor == end:
                return path + [neighbor]
            
            # Ne considérer que les pages indexées comme intermédiaires
            if neighbor in indexed_pages and neighbor not in visited:
                visited.add(neighbor)
                queue.append((neighbor, path + [neighbor]))
    
    return None


def fuzzy_search(query: str, pages: Set[str], limit: int = 10) -> List[str]:
    """Recherche approximative dans les pages"""
    query_lower = query.lower()
    
    # Correspondance exacte
    exact = [p for p in pages if p.lower() == query_lower]
    if exact:
        return exact
    
    # Commence par
    starts = [p for p in pages if p.lower().startswith(query_lower)]
    
    # Contient
    contains = [p for p in pages if query_lower in p.lower() and p not in starts]
    
    results = starts + contains
    return sorted(results, key=len)[:limit]


def interactive_select(query: str, pages: Set[str]) -> Optional[str]:
    """Permet à l'utilisateur de sélectionner parmi les résultats"""
    matches = fuzzy_search(query, pages, limit=15)
    
    if not matches:
        print(f"  Aucune page trouvée pour '{query}'")
        return None
    
    if len(matches) == 1:
        return matches[0]
    
    print(f"\n  Plusieurs pages correspondent à '{query}':")
    for i, page in enumerate(matches, 1):
        print(f"    {i}. {page}")
    
    while True:
        try:
            choice = input(f"\n  Choisir (1-{len(matches)}) ou 'q' pour annuler: ").strip()
            if choice.lower() == 'q':
                return None
            idx = int(choice) - 1
            if 0 <= idx < len(matches):
                return matches[idx]
        except ValueError:
            pass
        print("  Choix invalide")


def print_path(path: List[str]):
    """Affiche le chemin de manière visuelle"""
    print(f"\n{'='*60}")
    print(f"  CHEMIN TROUVÉ ({len(path)-1} clics)")
    print(f"{'='*60}\n")
    
    for i, page in enumerate(path):
        if i == 0:
            prefix = "  🚀 DÉPART"
        elif i == len(path) - 1:
            prefix = "  🎯 ARRIVÉE"
        else:
            prefix = f"  {i}."
        
        print(f"{prefix}: {page}")
        
        if i < len(path) - 1:
            print("       ↓")
    
    print(f"\n{'='*60}\n")


def main():
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Trouve le chemin le plus court entre deux pages Wikipedia"
    )
    parser.add_argument(
        '--graph', '-g',
        type=str,
        default="wiki_graph.json",
        help="Fichier du graphe (défaut: wiki_graph.json)"
    )
    parser.add_argument(
        '--start', '-s',
        type=str,
        default=None,
        help="Page de départ"
    )
    parser.add_argument(
        '--end', '-e',
        type=str,
        default=None,
        help="Page d'arrivée"
    )
    parser.add_argument(
        '--list', '-l',
        action='store_true',
        help="Lister toutes les pages indexées"
    )
    
    args = parser.parse_args()
    
    # Trouver le fichier du graphe
    graph_file = args.graph
    if not os.path.isabs(graph_file):
        base_dir = os.path.dirname(os.path.abspath(__file__))
        graph_file = os.path.join(base_dir, graph_file)
    
    if not os.path.exists(graph_file):
        print(f"Erreur: fichier '{graph_file}' non trouvé")
        print("Lance d'abord: python wiki_mapper.py --start 'France' --max-pages 100")
        return
    
    print(f"\nChargement du graphe: {os.path.basename(graph_file)}")
    adj, pages = load_graph(graph_file)
    print(f"Pages indexées: {len(pages)}")
    
    # Mode liste
    if args.list:
        print(f"\n{'='*60}")
        print("PAGES INDEXÉES")
        print(f"{'='*60}\n")
        for i, page in enumerate(sorted(pages), 1):
            links_count = len(adj.get(page, set()))
            print(f"  {i:3}. {page} ({links_count} liens)")
        return
    
    # Mode interactif ou arguments
    print(f"\n{'='*60}")
    print("WIKIPEDIA PATHFINDER")
    print(f"{'='*60}")
    
    # Page de départ
    if args.start:
        start = args.start
        matches = fuzzy_search(start, pages, limit=1)
        if matches:
            start = matches[0]
            print(f"\nDépart: {start}")
        else:
            start = interactive_select(start, pages)
    else:
        query = input("\nPage de départ: ").strip()
        start = interactive_select(query, pages)
    
    if not start:
        print("Annulé.")
        return
    
    # Page d'arrivée
    if args.end:
        end = args.end
        matches = fuzzy_search(end, pages, limit=1)
        if matches:
            end = matches[0]
            print(f"Arrivée: {end}")
        else:
            end = interactive_select(end, pages)
    else:
        query = input("Page d'arrivée: ").strip()
        end = interactive_select(query, pages)
    
    if not end:
        print("Annulé.")
        return
    
    # Chercher le chemin
    print(f"\nRecherche du chemin: {start} → {end}...")
    
    path = find_shortest_path(adj, start, end, pages)
    
    if path:
        print_path(path)
    else:
        print(f"\n❌ Aucun chemin trouvé entre '{start}' et '{end}'")
        print("   (Les deux pages ne sont peut-être pas connectées dans le graphe indexé)")
        print(f"\n   Conseil: augmente le nombre de pages avec --max-pages\n")


if __name__ == "__main__":
    main()
