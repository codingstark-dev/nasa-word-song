from __future__ import annotations

try:
    from moviepy import AudioFileClip, CompositeVideoClip, ImageClip
    from moviepy.video.fx import CrossFadeIn
    _IS_V2 = True
except ImportError:
    from moviepy.editor import AudioFileClip, CompositeVideoClip, ImageClip
    _IS_V2 = False


def _subclip(clip, start, end):
    if _IS_V2:
        return clip.subclipped(start, end)
    return clip.subclip(start, end)


def _with_start(clip, start):
    if _IS_V2:
        return clip.with_start(start)
    return clip.set_start(start)


def _with_duration(clip, duration):
    if _IS_V2:
        return clip.with_duration(duration)
    return clip.set_duration(duration)


def _with_position(clip, position):
    if _IS_V2:
        return clip.with_position(position)
    return clip.set_position(position)


def _with_audio(clip, audio):
    if _IS_V2:
        return clip.with_audio(audio)
    return clip.set_audio(audio)


def _resized(clip, *, height=None, width=None):
    if _IS_V2:
        if height is not None:
            return clip.resized(height=height)
        if width is not None:
            return clip.resized(width=width)
        return clip
    if height is not None:
        return clip.resize(height=height)
    if width is not None:
        return clip.resize(width=width)
    return clip


def _crossfadein(clip, duration):
    if _IS_V2:
        return clip.with_effects([CrossFadeIn(duration)])
    return clip.crossfadein(duration)


__all__ = [
    "AudioFileClip",
    "CompositeVideoClip",
    "ImageClip",
    "_subclip",
    "_with_start",
    "_with_duration",
    "_with_position",
    "_with_audio",
    "_resized",
    "_crossfadein",
]
