---
created: 2026-12-28
updated: 2026-12-28
---
# Spotify Extract

Outil CLI pour gérer le contenu textuel de podcasts à partir d'un lien Spotify :
- Validation de l'URL (`episode`, `show`, `track`).
- Récupération des métadonnées Spotify Web API (si identifiants fournis).
- Résolution d'un flux RSS public (ou utilisation d'un fichier audio local via `--audio`).
- Transcription avec horodatage (`faster-whisper`).
- Exports **Markdown**, **SRT** et **JSON** + recherche plein texte dans les transcripts.

## Installation

1. Créer l'environnement virtuel : `python3 -m venv .venv && source .venv/bin/activate`
2. Installer le paquet : `pip install -e .`
3. Configurer les variables : `cp .env.example .env`

## Utilisation

- Via flux RSS : `spotify-extract extract "https://open.spotify.com/episode/..." --rss "https://example.com/feed.xml" --out output/`
- Via audio local : `spotify-extract extract "https://open.spotify.com/episode/..." --audio episode.mp3 --out output/`
- Recherche : `spotify-extract search output/ "architecture"`
