from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import urlparse

SPOTIFY_PATH_RE = re.compile(r"^/(?:intl-[a-z]{2}/)?(episode|show|track)/([A-Za-z0-9]+)$")


@dataclass(frozen=True)
class SpotifyRef:
    kind: str
    spotify_id: str
    canonical_url: str


def parse_spotify_url(url: str) -> SpotifyRef:
    """Valide et extrait le type et l'identifiant d'une URL Spotify."""
    parsed = urlparse(url.strip())
    if parsed.scheme not in {"http", "https"}:
        raise ValueError(f"Schéma d'URL invalide : {url}")

    host = parsed.netloc.lower()
    if host not in {"open.spotify.com", "play.spotify.com"}:
        raise ValueError(f"Domaine Spotify non supporté : {host}")

    match = SPOTIFY_PATH_RE.match(parsed.path)
    if not match:
        raise ValueError(f"Format d'URL Spotify non reconnu : {parsed.path}")

    kind, spotify_id = match.groups()
    canonical_url = f"https://open.spotify.com/{kind}/{spotify_id}"
    return SpotifyRef(kind=kind, spotify_id=spotify_id, canonical_url=canonical_url)
