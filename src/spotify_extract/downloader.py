from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import urlparse

import feedparser
import httpx


def _safe_filename(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", name.strip()).strip("_")
    return cleaned or "episode"


def download_from_rss(rss_url: str, dest_dir: Path, episode_title: str | None = None) -> Path:
    """Télécharge le MP3 d'un épisode depuis un flux RSS public dans dest_dir."""
    feed = feedparser.parse(rss_url)
    entries = feed.entries or []
    if not entries:
        raise RuntimeError("Aucun épisode trouvé dans ce flux RSS.")

    chosen = entries[0]
    if episode_title:
        needle = episode_title.lower()
        for entry in entries:
            if needle in entry.get("title", "").lower():
                chosen = entry
                break

    audio_url = None
    for enclosure in chosen.get("enclosures", []):
        if enclosure.get("href"):
            audio_url = enclosure["href"]
            break
    if not audio_url:
        for link in chosen.get("links", []):
            if "audio" in link.get("type", ""):
                audio_url = link.get("href")
                break
    if not audio_url:
        raise RuntimeError("Aucun lien audio MP3 trouvé pour cet épisode.")

    title = chosen.get("title", "episode")
    ext = Path(urlparse(audio_url).path).suffix or ".mp3"
    dest_dir.mkdir(parents=True, exist_ok=True)
    out_path = dest_dir / f"{_safe_filename(title)}{ext}"

    with httpx.stream("GET", audio_url, follow_redirects=True, timeout=180.0) as resp:
        resp.raise_for_status()
        with open(out_path, "wb") as f:
            for chunk in resp.iter_bytes(chunk_size=65536):
                f.write(chunk)

    return out_path
