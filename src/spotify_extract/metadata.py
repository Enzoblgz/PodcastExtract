from __future__ import annotations

import base64
from dataclasses import dataclass
from typing import Any

import feedparser
import httpx

from .parser import SpotifyRef


@dataclass
class EpisodeMetadata:
    title: str
    show_name: str
    description: str
    duration_ms: int | None = None
    release_date: str | None = None
    audio_url: str | None = None
    source: str = "fallback"


def _get_spotify_token(client_id: str, client_secret: str) -> str:
    auth = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
    resp = httpx.post(
        "https://accounts.spotify.com/api/token",
        headers={"Authorization": f"Basic {auth}"},
        data={"grant_type": "client_credentials"},
        timeout=15.0,
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


def fetch_spotify_metadata(
    ref: SpotifyRef,
    client_id: str | None = None,
    client_secret: str | None = None,
) -> EpisodeMetadata:
    """Récupère les métadonnées via l'API Spotify si disponible, sinon un fallback propre."""
    if client_id and client_secret and ref.kind in {"episode", "track"}:
        token = _get_spotify_token(client_id, client_secret)
        endpoint = "episodes" if ref.kind == "episode" else "tracks"
        resp = httpx.get(
            f"https://api.spotify.com/v1/{endpoint}/{ref.spotify_id}",
            headers={"Authorization": f"Bearer {token}"},
            timeout=15.0,
        )
        if resp.status_code == 200:
            data: dict[str, Any] = resp.json()
            show_name = (
                data.get("show", {}).get("name")
                if ref.kind == "episode"
                else ", ".join(a.get("name", "") for a in data.get("artists", []))
            )
            return EpisodeMetadata(
                title=data.get("name", ref.spotify_id),
                show_name=show_name or "Spotify",
                description=data.get("description", ""),
                duration_ms=data.get("duration_ms"),
                release_date=data.get("release_date"),
                source="spotify_api",
            )

    return EpisodeMetadata(
        title=f"{ref.kind}_{ref.spotify_id}",
        show_name="Podcast Spotify",
        description="",
        source="fallback",
    )


def resolve_audio_from_rss(rss_url: str, episode_title: str | None = None) -> tuple[str | None, str]:
    """Cherche l'URL audio (enclosure) d'un épisode dans un flux RSS public."""
    feed = feedparser.parse(rss_url)
    entries = feed.entries or []
    if not entries:
        return None, feed.feed.get("title", "Podcast RSS")

    chosen = entries[0]
    if episode_title:
        needle = episode_title.lower()
        for entry in entries:
            if needle in entry.get("title", "").lower():
                chosen = entry
                break

    for enclosure in chosen.get("enclosures", []):
        href = enclosure.get("href")
        if href:
            return href, feed.feed.get("title", "Podcast RSS")

    for link in chosen.get("links", []):
        if "audio" in link.get("type", ""):
            return link.get("href"), feed.feed.get("title", "Podcast RSS")

    return None, feed.feed.get("title", "Podcast RSS")


def download_audio(audio_url: str, dest_path: str) -> None:
    with httpx.stream("GET", audio_url, follow_redirects=True, timeout=120.0) as resp:
        resp.raise_for_status()
        with open(dest_path, "wb") as f:
            for chunk in resp.iter_bytes(chunk_size=65536):
                f.write(chunk)
