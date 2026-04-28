from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

from ._moviepy_compat import AudioFileClip, _subclip

from . import landsat, transcribe, video


def _parse_time(value: str) -> float:
    value = value.strip()
    if ":" in value:
        parts = value.split(":")
        if len(parts) == 2:
            minutes, seconds = parts
            return float(minutes) * 60 + float(seconds)
        if len(parts) == 3:
            hours, minutes, seconds = parts
            return float(hours) * 3600 + float(minutes) * 60 + float(seconds)
        raise argparse.ArgumentTypeError(f"Invalid time format: {value}")
    return float(value)


def _resolve_audio_path(audio: Path, song: str | None) -> Path:
    if song:
        song_path = Path(song)
        if song_path.is_absolute() or song_path.exists():
            return song_path
        if audio.is_dir():
            return audio / song
        return song_path

    if audio.is_dir():
        raise SystemExit(
            f"--song is required when audio path is a directory.\n"
            f"Available songs in {audio}:\n  "
            + "\n  ".join(
                sorted(
                    p.name
                    for p in audio.iterdir()
                    if p.is_file()
                    and p.suffix.lower()
                    in (".mp3", ".wav", ".m4a", ".flac", ".aac", ".ogg", ".mp4", ".mov")
                )
            )
        )
    return audio


def _extract_segment(audio_path: Path, start: float, end: float) -> Path:
    audio = AudioFileClip(str(audio_path))
    segment = _subclip(audio, start, end)
    temp = Path(tempfile.gettempdir()) / f"nws_segment_{audio_path.stem}_{start}_{end}.mp3"
    segment.write_audiofile(str(temp), logger=None)
    audio.close()
    segment.close()
    return temp


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate lyric-synced Reels videos with NASA Landsat imagery."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    fetch_parser = sub.add_parser("fetch", help="Download Landsat images for a word/name")
    fetch_parser.add_argument("word", help="Word or name to fetch images for")
    fetch_parser.add_argument(
        "--output", "-o", type=Path, default=Path("./landsat_images"), help="Output directory"
    )

    transcribe_parser = sub.add_parser("transcribe", help="Transcribe an audio file with Whisper")
    transcribe_parser.add_argument("audio", type=Path, help="Path to audio file")
    transcribe_parser.add_argument(
        "--model", "-m", default="base", choices=["tiny", "base", "small", "medium", "large"],
        help="Whisper model size"
    )
    transcribe_parser.add_argument(
        "--output", "-o", type=Path, default=Path("transcription.json"), help="Output JSON path"
    )

    generate_parser = sub.add_parser("generate", help="Generate the final video")
    generate_parser.add_argument("audio", type=Path, help="Path to audio file or songs folder")
    generate_parser.add_argument("--song", type=str, help="Song filename when audio is a folder")
    generate_parser.add_argument("--images", "-i", type=Path, required=True, help="Landsat images folder")
    generate_parser.add_argument("--output", "-o", type=Path, default=Path("final_reel.mp4"), help="Output video path")
    generate_parser.add_argument("--transcription", "-t", type=Path, help="Pre-computed transcription JSON")
    generate_parser.add_argument("--crossfade", "-c", type=float, default=0.2, help="Crossfade duration in seconds")
    generate_parser.add_argument("--fallback", "-f", type=Path, help="Fallback image for missing letters")
    generate_parser.add_argument("--word-mode", action="store_true", help="Map full words instead of first letters")
    generate_parser.add_argument("--model", "-m", default="base", choices=["tiny", "base", "small", "medium", "large"])
    generate_parser.add_argument("--start", type=_parse_time, help="Start timestamp (seconds or MM:SS)")
    generate_parser.add_argument("--end", type=_parse_time, help="End timestamp (seconds or MM:SS)")

    args = parser.parse_args()

    if args.command == "fetch":
        print(f"Fetching Landsat images for: {args.word}")
        paths = landsat.download_word_images(args.word, args.output)
        print(f"Downloaded {len(paths)} images to {args.output}")
        return 0

    if args.command == "transcribe":
        print(f"Transcribing {args.audio} with Whisper ({args.model})...")
        words = transcribe.transcribe(args.audio, model_size=args.model)
        transcribe.save_transcription(words, args.output)
        print(f"Saved {len(words)} words to {args.output}")
        return 0

    if args.command == "generate":
        audio_path = _resolve_audio_path(args.audio, args.song)
        if not audio_path.exists():
            print(f"Error: Audio file not found: {audio_path}", file=sys.stderr)
            return 1

        segment_path = audio_path
        if args.start is not None or args.end is not None:
            start = args.start or 0.0
            end = args.end or AudioFileClip(str(audio_path)).duration
            print(f"Extracting segment {start}s -> {end}s from {audio_path.name}...")
            segment_path = _extract_segment(audio_path, start, end)
            print(f"Segment saved to {segment_path}")

        if args.transcription:
            words = transcribe.load_transcription(args.transcription)
            print(f"Loaded {len(words)} words from {args.transcription}")
        else:
            print(f"Transcribing {segment_path}...")
            words = transcribe.transcribe(segment_path, model_size=args.model)

        print(f"Generating video -> {args.output}")
        video.generate_video(
            words,
            args.images,
            segment_path,
            args.output,
            crossfade=args.crossfade,
            fallback_image=args.fallback,
            letter_mode=not args.word_mode,
        )
        print("Done!")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
