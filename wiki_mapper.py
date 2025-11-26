"""
Wikipedia Mapper - Cartographie des liens entre pages Wikipedia
Un système de bots qui parcourt Wikipedia et enregistre les connexions entre pages.
"""

import requests
from bs4 import BeautifulSoup
from urllib.parse import unquote
import time
import json
import re
import os
from typing import Set, Dict, List, Optional
from dataclasses import dataclass, field
from collections import deque
import threading
from concurrent.futures import ThreadPoolExecutor

try:
    from tqdm import tqdm
except ImportError:
    # Fallback si tqdm n'est pas installé
    class tqdm:
        def __init__(self, total=0, desc=""):
            self.total = total
            self.n = 0
            self.desc = desc
            print(f"{desc}: 0/{total}")

        def update(self, n=1):
            self.n += n
            print(f"\r{self.desc}: {self.n}/{self.total}", end="", flush=True)

        def set_postfix(self, d):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            print()


@dataclass
class WikiPage:
    """Représente une page Wikipedia"""
    title: str
    url: str
    links: Set[str] = field(default_factory=set)

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "url": self.url,
            "links": list(self.links)
        }


class WikiGraph:
    """Graphe de connexions entre pages Wikipedia"""

    def __init__(self):
        self.pages: Dict[str, WikiPage] = {}
        self.edges: List[tuple] = []
        self._lock = threading.Lock()

    def add_page(self, page: WikiPage):
        """Ajoute une page au graphe"""
        with self._lock:
            if page.title not in self.pages:
                self.pages[page.title] = page
                for link in page.links:
                    self.edges.append((page.title, link))

    def __len__(self):
        return len(self.pages)

    def get_stats(self) -> dict:
        """Retourne les statistiques du graphe"""
        return {
            "total_pages": len(self.pages),
            "total_edges": len(self.edges),
            "avg_links_per_page": len(self.edges) / max(len(self.pages), 1)
        }

    def save(self, filename: str):
        """Sauvegarde le graphe en JSON"""
        data = {
            "pages": {k: v.to_dict() for k, v in self.pages.items()},
            "edges": self.edges,
            "stats": self.get_stats()
        }
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)


class WikiBot:
    """Bot qui parcourt Wikipedia et extrait les liens"""

    WIKI_BASE_URL = "https://fr.wikipedia.org"

    def __init__(self, bot_id: int, delay: float = 1.0):
        self.bot_id = bot_id
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'WikiMapper/1.0 (Educational project)'
        })

    def _extract_title_from_url(self, url: str) -> Optional[str]:
        """Extrait le titre de la page depuis l'URL"""
        match = re.search(r'/wiki/([^#?]+)', url)
        if match:
            return unquote(match.group(1)).replace('_', ' ')
        return None

    def _is_valid_wiki_link(self, href: str) -> bool:
        """Vérifie si un lien est un lien Wikipedia valide"""
        if not href or not href.startswith('/wiki/'):
            return False

        excluded = ['Fichier:', 'Catégorie:', 'Aide:', 'Spécial:', 'Wikipédia:',
                    'Portail:', 'Modèle:', 'Discussion:', 'Projet:', 'File:',
                    'Category:', 'Help:', 'Special:', 'Wikipedia:', 'Portal:',
                    'Template:', 'Talk:', 'Project:', '#', '/w/']

        return not any(ex in href for ex in excluded)

    def fetch_page(self, url: str) -> Optional[WikiPage]:
        """Récupère une page et extrait ses liens"""
        try:
            response = self.session.get(url, timeout=15)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, 'html.parser')

            title_elem = soup.find('h1', {'id': 'firstHeading'})
            title = title_elem.get_text() if title_elem else self._extract_title_from_url(url)

            if not title:
                return None

            content = soup.find('div', {'id': 'mw-content-text'})
            if not content:
                return None

            links = set()
            for a in content.find_all('a', href=True):
                href = a['href']
                if self._is_valid_wiki_link(href):
                    link_title = self._extract_title_from_url(href)
                    if link_title:
                        links.add(link_title)

            time.sleep(self.delay)
            return WikiPage(title=title, url=url, links=links)

        except Exception as e:
            print(f"\n[Bot {self.bot_id}] Erreur: {e}")
            return None

    def get_random_page_url(self) -> Optional[str]:
        """Obtient l'URL d'une page aléatoire"""
        try:
            response = self.session.get(
                f"{self.WIKI_BASE_URL}/wiki/Spécial:Page_au_hasard",
                allow_redirects=True, timeout=10
            )
            return response.url
        except:
            return None


class WikiMapper:
    """Gestionnaire principal de cartographie Wikipedia"""

    def __init__(self, num_bots: int = 3, delay: float = 1.0):
        self.num_bots = num_bots
        self.delay = delay
        self.graph = WikiGraph()
        self.visited: Set[str] = set()
        self.queue: deque = deque()
        self._lock = threading.Lock()
        self._stop = False

    def _get_next_title(self) -> Optional[str]:
        """Récupère le prochain titre à visiter"""
        with self._lock:
            while self.queue:
                title = self.queue.popleft()
                if title not in self.visited:
                    self.visited.add(title)
                    return title
        return None

    def _add_to_queue(self, titles: Set[str]):
        """Ajoute des titres à la file"""
        with self._lock:
            for title in titles:
                if title not in self.visited:
                    self.queue.append(title)

    def _worker(self, bot: WikiBot, max_pages: int, progress: tqdm):
        """Worker pour chaque bot"""
        while not self._stop and len(self.graph) < max_pages:
            title = self._get_next_title()

            if not title:
                time.sleep(0.3)
                continue

            url = f"https://fr.wikipedia.org/wiki/{title.replace(' ', '_')}"
            page = bot.fetch_page(url)

            if page:
                self.graph.add_page(page)
                self._add_to_queue(page.links)
                progress.update(1)
                progress.set_postfix(
                    {'pages': len(self.graph), 'queue': len(self.queue)})

    def crawl(self, start_url: str, max_pages: int = 100):
        """Lance le crawl"""
        print(f"\n{'='*60}")
        print(f"Wikipedia Mapper")
        print(f"Départ: {start_url}")
        print(f"Bots: {self.num_bots} | Max pages: {max_pages}")
        print(f"{'='*60}\n")

        # Charger la page de départ
        bot = WikiBot(0, self.delay)
        start_page = bot.fetch_page(start_url)

        if not start_page:
            print("Erreur: impossible de charger la page de départ")
            return

        self.graph.add_page(start_page)
        self.visited.add(start_page.title)
        self._add_to_queue(start_page.links)

        print(f"Page: {start_page.title}")
        print(f"Liens trouvés: {len(start_page.links)}\n")

        if max_pages <= 1:
            return

        self._stop = False

        with tqdm(total=max_pages, desc="Crawling") as progress:
            progress.update(1)

            with ThreadPoolExecutor(max_workers=self.num_bots) as executor:
                bots = [WikiBot(i+1, self.delay) for i in range(self.num_bots)]
                futures = [executor.submit(
                    self._worker, b, max_pages, progress) for b in bots]

                try:
                    while len(self.graph) < max_pages:
                        time.sleep(0.5)
                        if not self.queue and all(f.done() for f in futures):
                            break
                except KeyboardInterrupt:
                    print("\nArrêt...")

                self._stop = True

        print(f"\n{'='*60}")
        print(
            f"Terminé! {len(self.graph)} pages, {len(self.graph.edges)} liens")
        print(f"{'='*60}\n")

    def save(self, filename: str):
        """Sauvegarde les résultats"""
        base_dir = os.path.dirname(os.path.abspath(__file__))

        if not os.path.isabs(filename):
            filename = os.path.join(base_dir, filename)

        if len(self.graph) == 0:
            print("Aucune page à sauvegarder!")
            return

        # Sauvegarder le graphe complet
        self.graph.save(filename)
        print(f"Sauvegardé: {filename}")

        # Sauvegarder la version visualisation
        viz_filename = filename.replace('.json', '_viz.json')
        nodes = [{"id": p.title, "url": p.url, "link_count": len(p.links)}
                 for p in self.graph.pages.values()]

        # Ne garder que les liens entre pages visitées
        visited_titles = set(self.graph.pages.keys())
        links = [{"source": s, "target": t}
                 for s, t in self.graph.edges if t in visited_titles]

        with open(viz_filename, 'w', encoding='utf-8') as f:
            json.dump({"nodes": nodes, "links": links},
                      f, ensure_ascii=False, indent=2)

        print(f"Sauvegardé: {viz_filename}")


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Wikipedia Mapper")
    parser.add_argument('--start', '-s', type=str, default=None,
                        help="Page de départ (titre ou URL)")
    parser.add_argument('--max-pages', '-m', type=int, default=50,
                        help="Nombre max de pages (défaut: 50)")
    parser.add_argument('--bots', '-b', type=int, default=3,
                        help="Nombre de bots (défaut: 3)")
    parser.add_argument('--delay', '-d', type=float, default=1.0,
                        help="Délai entre requêtes en sec (défaut: 1.0)")
    parser.add_argument('--output', '-o', type=str, default="wiki_graph.json",
                        help="Fichier de sortie")

    args = parser.parse_args()

    mapper = WikiMapper(num_bots=args.bots, delay=args.delay)

    if args.start:
        if args.start.startswith('http'):
            start_url = args.start
        else:
            start_url = f"https://fr.wikipedia.org/wiki/{args.start.replace(' ', '_')}"
    else:
        bot = WikiBot(0, args.delay)
        start_url = bot.get_random_page_url()
        if not start_url:
            print("Erreur: impossible d'obtenir une page aléatoire")
            return

    mapper.crawl(start_url, args.max_pages)
    mapper.save(args.output)


if __name__ == "__main__":
    main()
