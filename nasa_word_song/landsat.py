import os
import random
import requests
from pathlib import Path

BASE_URL = "https://science.nasa.gov/specials/your-name-in-landsat/images"
MAX_VARIANTS_PER_LETTER = 4


def download_letter_image(letter: str, output_dir: Path, variant: int | None = None) -> Path | None:
    """Download a Landsat image for a single letter.

    NASA provides up to 4 variants per letter (e.g., a_0.jpg ... a_3.jpg).
    If variant is None, a random available variant is chosen.
    Returns the path to the saved image, or None if no image was found.
    """
    letter = letter.lower()
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    if variant is None:
        variants = list(range(MAX_VARIANTS_PER_LETTER))
        random.shuffle(variants)
    else:
        variants = [variant]

    for v in variants:
        url = f"{BASE_URL}/{letter}_{v}.jpg"
        response = requests.get(url, timeout=30)
        if response.status_code == 200:
            out_path = output_dir / f"{letter}_{v}.jpg"
            out_path.write_bytes(response.content)
            return out_path

    return None


def download_word_images(word: str, output_dir: Path) -> list[Path]:
    """Download Landsat images for every letter in *word*.

    Returns a list of paths in the same order as the letters.
    If a letter cannot be downloaded, it is silently skipped.
    """
    paths = []
    for char in word:
        if not char.isalpha():
            continue
        path = download_letter_image(char, output_dir)
        if path:
            paths.append(path)
    return paths


def ensure_images(word: str, image_dir: Path) -> list[Path]:
    """Ensure that every letter in *word* has a cached image in *image_dir*.

    Downloads missing images on the fly. Returns the ordered list of paths.
    """
    image_dir = Path(image_dir)
    image_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for char in word:
        if not char.isalpha():
            continue
        char = char.lower()
        existing = sorted(image_dir.glob(f"{char}_*.jpg"))
        if existing:
            paths.append(existing[0])
            continue
        downloaded = download_letter_image(char, image_dir)
        if downloaded:
            paths.append(downloaded)
    return paths
