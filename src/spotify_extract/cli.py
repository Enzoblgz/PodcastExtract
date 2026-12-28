from __future__ import annotations

import argparse
import os
import tempfile
from pathlib import Path

from dotenv import load_dotenv

from .indexer import export_transcript, search_transcripts
from .metadata import download_audio, fetch_spotify_metadata, resolve_audio_from_rss
from .parser import parse_spotify_url
from .transcriber import transcribe_audio


def cmd_extract(args: argparse.Namespace) -> int:
    load_dotenv()
    ref = parse_spotify_url(args.url)
    meta = fetch_spotify_metadata(
        ref,
        client_id=os.getenv("SPOTIFY_CLIENT_ID") or None,
        client_secret=os.getenv("SPOTIFY_CLIENT_SECRET") or None,
    )

    out_dir = Path(args.out)
    model_size = args.model or os.getenv("WHISPER_MODEL", "small")
    device = args.whisper_device if hasattr(args, "whisper_device") else os.getenv("WHISPER_DEVICE", "auto")

    if args.audio:
        audio_path = Path(args.audio)
        if not audio_path.exists():
            raise FileNotFoundError(f"Fichier audio introuvable : {audio_path}")
        result = transcribe_audio(str(audio_path), model_size=model_size, device=device, language=args.lang)
    elif args.rss:
        audio_url, rss_show = resolve_audio_from_rss(args.rss, episode_title=args.episode_title)
        if not audio_url:
            raise RuntimeError("Aucun flux audio trouvé dans le RSS. Passe un fichier via --audio.")
        if meta.show_name == "Podcast Spotify":
            meta.show_name = rss_show
        with tempfile.TemporaryDirectory() as tmp:
            tmp_audio = Path(tmp) / "episode.mp3"
            download_audio(audio_url, str(tmp_audio))
            result = transcribe_audio(str(tmp_audio), model_size=model_size, device=device, language=args.lang)
    else:
        raise ValueError("Fournis --audio <fichier> ou --rss <url_flux_public> pour transcrire l'épisode.")

    saved_dir = export_transcript(out_dir, ref, meta, result)
    print(f"Transcript exporté dans : {saved_dir}")
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    hits = search_transcripts(Path(args.out), args.query)
    for path, start, text in hits:
        mins, secs = divmod(int(start), 60)
        print(f"[{mins:02d}:{secs:02d}] ({path.parent.name}) {text}")
    print(f"{len(hits)} résultat(s).")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="spotify-extract")
    sub = parser.add_subparsers(dest="command", required=True)

    p_extract = sub.add_parser("extract", help="Extraire et indexer un épisode")
    p_extract.add_argument("url", help="URL Spotify (episode, show ou track)")
    p_extract.add_argument("--rss", help="URL du flux RSS public du podcast")
    p_extract.add_argument("--audio", help="Chemin vers un fichier audio local")
    p_extract.add_argument("--episode-title", help="Titre partiel pour cibler l'épisode dans le RSS")
    p_extract.add_argument("--lang", help="Code langue forcé (ex: fr, en, it)")
    p_extract.add_argument("--model", help="Taille Whisper (tiny, base, small, medium, large-v3)")
    p_extract.add_argument("--out", default="output", help="Dossier de sortie")
    p_extract.set_defaults(func=cmd_extract)

    p_search = sub.add_parser("search", help="Rechercher dans les transcripts JSON")
    p_search.add_argument("out", help="Dossier contenant les transcripts")
    p_search.add_argument("query", help="Terme ou expression à rechercher")
    p_search.set_defaults(func=cmd_search)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)
