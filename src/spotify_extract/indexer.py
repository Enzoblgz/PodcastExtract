from __future__ import annotations

import json
import re
from pathlib import Path

from .metadata import EpisodeMetadata
from .parser import SpotifyRef
from .transcriber import TranscriptResult


def _format_srt_time(seconds: float) -> str:
    millis = int(round(seconds * 1000))
    hours, rem = divmod(millis, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def _format_mmss(seconds: float) -> str:
    total = int(seconds)
    mins, secs = divmod(total, 60)
    return f"{mins:02d}:{secs:02d}"


def slugify(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "-", value.strip().lower()).strip("-")
    return cleaned or "episode"


def export_transcript(
    out_dir: Path,
    ref: SpotifyRef,
    meta: EpisodeMetadata,
    transcript: TranscriptResult,
) -> Path:
    """Écrit transcript.md, transcript.srt et transcript.json dans un dossier dédié."""
    episode_dir = out_dir / slugify(f"{meta.show_name}-{ref.spotify_id}")
    episode_dir.mkdir(parents=True, exist_ok=True)

    md_lines = [
        f"# {meta.title}",
        "",
        f"- **Podcast / Source** : {meta.show_name}",
        f"- **Lien Spotify** : {ref.canonical_url}",
        f"- **Langue détectée** : {transcript.language}",
        "",
        "## Transcript horodaté",
        "",
    ]
    for seg in transcript.segments:
        md_lines.append(f"- **[{_format_mmss(seg.start)}]** {seg.text}")
    (episode_dir / "transcript.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    srt_blocks = []
    for seg in transcript.segments:
        srt_blocks.append(
            f"{seg.index}\n{_format_srt_time(seg.start)} --> {_format_srt_time(seg.end)}\n{seg.text}\n"
        )
    (episode_dir / "transcript.srt").write_text("\n".join(srt_blocks), encoding="utf-8")

    payload = {
        "spotify_url": ref.canonical_url,
        "spotify_id": ref.spotify_id,
        "kind": ref.kind,
        "title": meta.title,
        "show_name": meta.show_name,
        "language": transcript.language,
        "segments": [
            {"index": s.index, "start": s.start, "end": s.end, "text": s.text}
            for s in transcript.segments
        ],
    }
    (episode_dir / "transcript.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return episode_dir


def search_transcripts(out_dir: Path, query: str) -> list[tuple[Path, float, str]]:
    """Recherche plein texte insensible à la casse dans les fichiers transcript.json."""
    needle = query.lower()
    hits: list[tuple[Path, float, str]] = []
    for json_path in out_dir.rglob("transcript.json"):
        data = json.loads(json_path.read_text(encoding="utf-8"))
        for seg in data.get("segments", []):
            text = seg.get("text", "")
            if needle in text.lower():
                hits.append((json_path, float(seg.get("start", 0.0)), text))
    return hits
