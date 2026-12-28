from __future__ import annotations

from dataclasses import dataclass

from faster_whisper import WhisperModel


@dataclass
class TranscriptSegment:
    index: int
    start: float
    end: float
    text: str


@dataclass
class TranscriptResult:
    language: str
    segments: list[TranscriptSegment]

    @property
    def full_text(self) -> str:
        return "\n".join(seg.text.strip() for seg in self.segments if seg.text.strip())


def transcribe_audio(
    audio_path: str,
    model_size: str = "small",
    device: str = "auto",
    language: str | None = None,
) -> TranscriptResult:
    """Transcrit un fichier audio local avec horodatage via faster-whisper."""
    compute_type = "int8" if device == "cpu" else "default"
    model = WhisperModel(model_size, device=device, compute_type=compute_type)

    segments_iter, info = model.transcribe(
        audio_path,
        language=language,
        vad_filter=True,
        beam_size=5,
    )

    segments: list[TranscriptSegment] = []
    for idx, seg in enumerate(segments_iter, start=1):
        segments.append(
            TranscriptSegment(
                index=idx,
                start=float(seg.start),
                end=float(seg.end),
                text=seg.text.strip(),
            )
        )

    return TranscriptResult(language=info.language or "unknown", segments=segments)
