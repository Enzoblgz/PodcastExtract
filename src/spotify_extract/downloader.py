from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import urlparse

import feedparser
import httpx


def _safe_filename(name: str) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|]+', "_", name).strip()
    return re.sub(r"\s+", "_", cleaned) or "episode"


def download_from_rss(
    rss_url: str,
    dest_dir: Path,
    episode_title: str | None = None,
    show_progress: bool = True,
) -> Path:
    """Télécharge l'audio d'un épisode depuis un flux RSS public avec pourcentage."""
    feed = feedparser.parse(rss_url)
    entries = getattr(feed, "entries", []) or []
    if not entries:
        raise RuntimeError("Aucun épisode trouvé dans ce flux RSS.")

    chosen = entries[0]
    if episode_title:
        needle = episode_title.lower()
        for entry in entries:
            title = (entry.get("title") or "").lower()
            if needle in title:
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
        total_header = resp.headers.get("Content-Length")
        total = int(total_header) if total_header and total_header.isdigit() else None
        downloaded = 0
        last_pct = -1

        with open(out_path, "wb") as f:
            for chunk in resp.iter_bytes(chunk_size=65536):
                if not chunk:
                    continue
                f.write(chunk)
                downloaded += len(chunk)

                if show_progress:
                    if total:
                        pct = min(100, int(downloaded * 100 / total))
                        if pct != last_pct:
                            last_pct = pct
                            mb_done = downloaded / (1024 * 1024)
                            mb_total = total / (1024 * 1024)
                            sys.stdout.write(
                                f"\rTéléchargement MP3 : {pct:3d}% ({mb_done:.1f}/{mb_total:.1f} Mo)"
                            )
                            sys.stdout.flush()
                    else:
                        mb_done = downloaded / (1024 * 1024)
                        sys.stdout.write(f"\rTéléchargement MP3 : {mb_done:.1f} Mo")
                        sys.stdout.flush()

    if show_progress:
        sys.stdout.write("\n")
        sys.stdout.flush()

    return out_path
