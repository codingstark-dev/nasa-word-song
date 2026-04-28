from __future__ import annotations

import json
import os
import warnings
from pathlib import Path

import whisper


def transcribe(audio_path: str | Path, model_size: str = "base", word_timestamps: bool = True) -> list[dict]:
    """Transcribe an audio file with Whisper and return word-level metadata.

    Each returned dict has:
        - word: str   (lowercased, punctuation stripped)
        - start: float
        - end: float
    """
    audio_path = Path(audio_path)
    if not audio_path.exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    model = whisper.load_model(model_size)
    result = model.transcribe(str(audio_path), word_timestamps=word_timestamps, fp16=False)

    words = []
    for segment in result.get("segments", []):
        for w in segment.get("words", []):
            raw = w.get("word", "").strip()
            clean = "".join(ch for ch in raw if ch.isalnum()).lower()
            if clean:
                words.append({
                    "word": clean,
                    "start": w["start"],
                    "end": w["end"],
                })
    return words


def save_transcription(words: list[dict], output_path: str | Path) -> None:
    """Save word-level transcription metadata to a JSON file."""
    output_path = Path(output_path)
    output_path.write_text(json.dumps(words, indent=2), encoding="utf-8")


def load_transcription(path: str | Path) -> list[dict]:
    """Load word-level transcription metadata from a JSON file."""
    return json.loads(Path(path).read_text(encoding="utf-8"))
