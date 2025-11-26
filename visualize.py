"""
Visualisation du graphe Wikipedia avec matplotlib et networkx
"""

import json
import networkx as nx
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import argparse
from pathlib import Path


def load_graph(filename: str) -> tuple:
    """Charge le graphe depuis un fichier JSON de visualisation"""
    with open(filename, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    nodes = data.get('nodes', [])
    links = data.get('links', [])
    
    return nodes, links


def create_networkx_graph(nodes: list, links: list) -> nx.DiGraph:
    """Crée un graphe NetworkX à partir des données"""
    G = nx.DiGraph()
    
    # Ajouter les noeuds
    for node in nodes:
        G.add_node(
            node['id'],
            url=node.get('url', ''),
            link_count=node.get('link_count', 0)
        )
    
    # Ajouter les arêtes
    for link in links:
        if link['source'] in G.nodes and link['target'] in G.nodes:
            G.add_edge(link['source'], link['target'])
    
    return G


def visualize_graph(G: nx.DiGraph, output_file: str = None, 
                   max_nodes: int = 100, layout: str = 'spring'):
    """Visualise le graphe avec matplotlib"""
    
    # Si trop de noeuds, prendre les plus connectés
    if len(G.nodes) > max_nodes:
        # Calculer le degré total (entrant + sortant)
        degrees = dict(G.degree())
        top_nodes = sorted(degrees.keys(), key=lambda x: degrees[x], reverse=True)[:max_nodes]
        G = G.subgraph(top_nodes).copy()
    
    if len(G.nodes) == 0:
        print("Aucun noeud à visualiser")
        return
    
    # Choisir le layout
    print(f"Calcul du layout '{layout}'...")
    if layout == 'spring':
        pos = nx.spring_layout(G, k=2, iterations=50, seed=42)
    elif layout == 'kamada_kawai':
        pos = nx.kamada_kawai_layout(G)
    elif layout == 'circular':
        pos = nx.circular_layout(G)
    elif layout == 'shell':
        pos = nx.shell_layout(G)
    else:
        pos = nx.spring_layout(G, seed=42)
    
    # Calculer les tailles des noeuds basées sur le degré
    degrees = dict(G.degree())
    max_degree = max(degrees.values()) if degrees else 1
    node_sizes = [300 + (degrees[node] / max_degree) * 2000 for node in G.nodes]
    
    # Couleurs basées sur le degré sortant (nombre de liens)
    out_degrees = dict(G.out_degree())
    max_out = max(out_degrees.values()) if out_degrees else 1
    node_colors = [out_degrees[node] / max_out for node in G.nodes]
    
    # Créer la figure
    fig, ax = plt.subplots(1, 1, figsize=(16, 12))
    fig.patch.set_facecolor('#1a1a2e')
    ax.set_facecolor('#1a1a2e')
    
    # Dessiner les arêtes
    nx.draw_networkx_edges(
        G, pos, ax=ax,
        edge_color='#4a4a6a',
        alpha=0.3,
        arrows=True,
        arrowsize=10,
        arrowstyle='-|>',
        connectionstyle='arc3,rad=0.1',
        width=0.5
    )
    
    # Dessiner les noeuds
    nodes_draw = nx.draw_networkx_nodes(
        G, pos, ax=ax,
        node_size=node_sizes,
        node_color=node_colors,
        cmap=plt.cm.plasma,
        alpha=0.9
    )
    
    # Ajouter une barre de couleur
    cbar = plt.colorbar(nodes_draw, ax=ax, shrink=0.5, label='Nombre de liens sortants')
    cbar.ax.yaxis.label.set_color('white')
    cbar.ax.tick_params(colors='white')
    
    # Labels pour les noeuds les plus importants
    top_nodes = sorted(degrees.keys(), key=lambda x: degrees[x], reverse=True)[:20]
    labels = {node: node[:25] + '...' if len(node) > 25 else node for node in top_nodes}
    
    nx.draw_networkx_labels(
        G, pos, labels, ax=ax,
        font_size=8,
        font_color='white',
        font_weight='bold'
    )
    
    # Titre et informations
    ax.set_title(
        f'Cartographie Wikipedia\n{len(G.nodes)} pages - {len(G.edges)} liens',
        fontsize=16,
        color='white',
        pad=20
    )
    
    ax.axis('off')
    plt.tight_layout()
    
    if output_file:
        plt.savefig(output_file, dpi=150, facecolor='#1a1a2e', edgecolor='none')
        print(f"Graphe sauvegardé dans: {output_file}")
    else:
        plt.show()
    
    plt.close()


def print_statistics(G: nx.DiGraph):
    """Affiche les statistiques du graphe"""
    print("\n" + "="*60)
    print("STATISTIQUES DU GRAPHE")
    print("="*60)
    
    print(f"\nNoeuds (pages): {G.number_of_nodes()}")
    print(f"Arêtes (liens): {G.number_of_edges()}")
    
    if G.number_of_nodes() > 0:
        # Degré moyen
        avg_degree = sum(dict(G.degree()).values()) / G.number_of_nodes()
        print(f"Degré moyen: {avg_degree:.2f}")
        
        # Pages les plus connectées
        in_degrees = dict(G.in_degree())
        out_degrees = dict(G.out_degree())
        
        print("\n--- Pages les plus référencées (liens entrants) ---")
        top_in = sorted(in_degrees.items(), key=lambda x: x[1], reverse=True)[:10]
        for i, (node, degree) in enumerate(top_in, 1):
            print(f"  {i}. {node}: {degree} liens")
        
        print("\n--- Pages avec le plus de liens (liens sortants) ---")
        top_out = sorted(out_degrees.items(), key=lambda x: x[1], reverse=True)[:10]
        for i, (node, degree) in enumerate(top_out, 1):
            print(f"  {i}. {node}: {degree} liens")
        
        # Composantes connexes (pour graphe non-dirigé)
        undirected = G.to_undirected()
        components = list(nx.connected_components(undirected))
        print(f"\nComposantes connexes: {len(components)}")
        if len(components) > 1:
            sizes = sorted([len(c) for c in components], reverse=True)
            print(f"Tailles: {sizes[:5]}{'...' if len(sizes) > 5 else ''}")
        
        # Densité
        density = nx.density(G)
        print(f"Densité du graphe: {density:.4f}")
    
    print("="*60 + "\n")


def find_path(G: nx.DiGraph, source: str, target: str):
    """Trouve le chemin le plus court entre deux pages"""
    # Recherche insensible à la casse
    source_match = None
    target_match = None
    
    for node in G.nodes:
        if node.lower() == source.lower():
            source_match = node
        if node.lower() == target.lower():
            target_match = node
    
    if not source_match:
        print(f"Page source '{source}' non trouvée dans le graphe")
        return
    if not target_match:
        print(f"Page cible '{target}' non trouvée dans le graphe")
        return
    
    try:
        path = nx.shortest_path(G, source_match, target_match)
        print(f"\nChemin trouvé ({len(path)-1} clics):")
        print(" -> ".join(path))
    except nx.NetworkXNoPath:
        print(f"\nAucun chemin trouvé entre '{source_match}' et '{target_match}'")


def main():
    parser = argparse.ArgumentParser(
        description="Visualisation du graphe Wikipedia"
    )
    parser.add_argument(
        'input',
        type=str,
        help="Fichier JSON du graphe (format _viz.json)"
    )
    parser.add_argument(
        '--output', '-o',
        type=str,
        default=None,
        help="Fichier image de sortie (PNG)"
    )
    parser.add_argument(
        '--max-nodes', '-n',
        type=int,
        default=100,
        help="Nombre max de noeuds à afficher (défaut: 100)"
    )
    parser.add_argument(
        '--layout', '-l',
        type=str,
        choices=['spring', 'kamada_kawai', 'circular', 'shell'],
        default='spring',
        help="Type de layout (défaut: spring)"
    )
    parser.add_argument(
        '--stats',
        action='store_true',
        help="Afficher uniquement les statistiques"
    )
    parser.add_argument(
        '--path',
        nargs=2,
        metavar=('SOURCE', 'TARGET'),
        help="Trouver le chemin entre deux pages"
    )
    
    args = parser.parse_args()
    
    if not Path(args.input).exists():
        print(f"Erreur: fichier '{args.input}' non trouvé")
        return
    
    print(f"Chargement du graphe depuis {args.input}...")
    nodes, links = load_graph(args.input)
    G = create_networkx_graph(nodes, links)
    
    print_statistics(G)
    
    if args.path:
        find_path(G, args.path[0], args.path[1])
    
    if not args.stats:
        visualize_graph(G, args.output, args.max_nodes, args.layout)


if __name__ == "__main__":
    main()
