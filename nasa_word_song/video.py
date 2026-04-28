from __future__ import annotations

import os
import random
import tempfile
from pathlib import Path

from ._moviepy_compat import (
    AudioFileClip,
    CompositeVideoClip,
    ImageClip,
    _crossfadein,
    _resized,
    _with_audio,
    _with_duration,
    _with_position,
    _with_start,
)
from PIL import Image

REELS_RESOLUTION = (1080, 1920)


def _blank_image(target_size: tuple[int, int], output_path: Path) -> str:
    Image.new("RGB", target_size, (0, 0, 0)).save(output_path)
    return str(output_path)


def _load_or_fallback(image_path: str | Path | None, fallback_path: str | Path | None, target_size: tuple[int, int]) -> str:
    if image_path and Path(image_path).exists():
        return str(image_path)
    if fallback_path and Path(fallback_path).exists():
        return str(fallback_path)
    temp = Path(tempfile.gettempdir()) / "nws_blank.jpg"
    return _blank_image(target_size, temp)


def _prepare_image(image_path: str | Path, target_size: tuple[int, int]) -> str:
    """Resize and crop an image to fill the target vertical resolution while maintaining aspect ratio."""
    img = Image.open(image_path)
    target_w, target_h = target_size

    img_ratio = img.width / img.height
    target_ratio = target_w / target_h

    if img_ratio > target_ratio:
        new_height = target_h
        new_width = int(new_height * img_ratio)
        img = img.resize((new_width, new_height), Image.LANCZOS)
        left = (img.width - target_w) // 2
        img = img.crop((left, 0, left + target_w, target_h))
    else:
        new_width = target_w
        new_height = int(new_width / img_ratio)
        img = img.resize((new_width, new_height), Image.LANCZOS)
        top = (img.height - target_h) // 2
        img = img.crop((0, top, target_w, top + target_h))

    temp_path = Path(image_path).with_suffix(".prepared.jpg")
    img.save(temp_path, quality=95)
    return str(temp_path)


def generate_video(
    words: list[dict],
    image_dir: str | Path,
    audio_path: str | Path,
    output_path: str | Path,
    *,
    resolution: tuple[int, int] = REELS_RESOLUTION,
    crossfade: float = 0.2,
    fallback_image: str | Path | None = None,
    letter_mode: bool = True,
) -> None:
    """Stitch Landsat images into a lyric-synced Reels video.

    Args:
        words: List of dicts from *transcribe.transcribe()*.
        image_dir: Folder containing cached Landsat images.
        audio_path: Path to the audio file.
        output_path: Where to write the final MP4.
        resolution: Output video size (width, height).
        crossfade: Crossfade duration in seconds.
        fallback_image: Image to use when a letter/word is missing.
        letter_mode: If True, map each *word* to its first letter's image
                     (replicates the NASA Landsat letter style).
                     If False, map the full word to an image file.
    """
    image_dir = Path(image_dir)
    audio = AudioFileClip(str(audio_path))
    clips = []

    for i, data in enumerate(words):
        word = data["word"]
        start = data["start"]
        end = data["end"]
        duration = end - start

        if letter_mode:
            key = word[0] if word else ""
            candidates = list(image_dir.glob(f"{key}_*.jpg"))
            if candidates:
                img_path = random.choice(candidates)
            else:
                img_path = fallback_image
        else:
            img_path = image_dir / f"{word}.jpg"
            if not img_path.exists():
                img_path = fallback_image

        img_path = _load_or_fallback(img_path, fallback_image, resolution)
        prepared = _prepare_image(img_path, resolution)

        clip = _with_position(
            _resized(
                _with_duration(
                    _with_start(ImageClip(prepared), start),
                    duration + crossfade,
                ),
                height=resolution[1],
            ),
            "center",
        )

        if i > 0:
            clip = _crossfadein(clip, crossfade)

        clips.append(clip)

    video = CompositeVideoClip(clips, size=resolution)
    video = _with_duration(_with_audio(video, audio), audio.duration)

    video.write_videofile(
        str(output_path),
        fps=30,
        codec="libx264",
        audio_codec="aac",
        threads=os.cpu_count() or 4,
        logger=None,
    )

    video.close()
    audio.close()
    for c in clips:
        c.close()

    for p in Path(image_dir).glob("*.prepared.jpg"):
        p.unlink(missing_ok=True)
