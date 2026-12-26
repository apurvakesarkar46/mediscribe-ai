"""Secure audio validation, FFmpeg preprocessing, and private storage service."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import uuid
import wave
from dataclasses import dataclass
from typing import Optional, Tuple

from app.core.config import get_settings

ALLOWED_EXTENSIONS = {".wav", ".mp3", ".m4a", ".webm", ".ogg"}
ALLOWED_CONTENT_TYPES = {
    "audio/wav",
    "audio/x-wav",
    "audio/wave",
    "audio/mpeg",
    "audio/mp3",
    "audio/mp4",
    "audio/x-m4a",
    "audio/m4a",
    "audio/webm",
    "video/webm",
    "audio/ogg",
    "application/octet-stream",
}

# Magic byte signatures for basic integrity checks
MAGIC_HEADERS = {
    ".wav": [b"RIFF"],
    ".mp3": [b"ID3", b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"],
    ".m4a": [b"ftyp"],
    ".webm": [b"\x1a\x45\xdf\xa3"],
    ".ogg": [b"OggS"],
}


class AudioValidationError(ValueError):
    """Raised when an uploaded audio file fails validation."""


@dataclass
class SavedAudioInfo:
    stored_filename: str
    storage_path: str
    file_size_bytes: int
    duration_seconds: Optional[float]
    sample_rate: Optional[int]
    checksum_sha256: str


def _has_ffmpeg() -> bool:
    return shutil.which("ffmpeg") is not None


def _probe_wav(path: Path) -> Tuple[Optional[float], Optional[int]]:
    try:
        with wave.open(str(path), "rb") as wf:
            frames = wf.getnframes()
            rate = wf.getframerate()
            if rate <= 0:
                return None, None
            duration = round(frames / float(rate), 2)
            return duration, rate
    except Exception:
        return None, None


def _probe_ffprobe(path: Path) -> Tuple[Optional[float], Optional[int]]:
    if not shutil.which("ffprobe"):
        return None, None
    try:
        cmd = [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration:stream=sample_rate",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        if result.returncode != 0:
            return None, None
        lines = [ln.strip() for ln in result.stdout.splitlines() if ln.strip()]
        sample_rate = None
        duration = None
        for ln in lines:
            try:
                val = float(ln)
                if val > 1000 and sample_rate is None:
                    sample_rate = int(val)
                elif duration is None:
                    duration = round(val, 2)
            except ValueError:
                continue
        return duration, sample_rate
    except Exception:
        return None, None


def validate_and_save_audio(
    *,
    filename: str,
    content_type: str,
    raw_bytes: bytes,
) -> SavedAudioInfo:
    settings = get_settings()
    settings.ensure_storage_dirs()

    safe_name = os.path.basename(filename or "recording.webm")
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise AudioValidationError(
            f"Unsupported audio format '{ext or 'unknown'}'. Allowed formats: {', '.join(sorted(ALLOWED_EXTENSIONS))}."
        )

    if not raw_bytes or len(raw_bytes) == 0:
        raise AudioValidationError("Audio file is empty (0 bytes).")

    if len(raw_bytes) > settings.max_audio_size_bytes:
        raise AudioValidationError(
            f"Audio file exceeds maximum size of {settings.MAX_AUDIO_SIZE_MB} MB."
        )

    normalized_ct = (content_type or "application/octet-stream").split(";")[0].strip().lower()
    if normalized_ct not in ALLOWED_CONTENT_TYPES:
        raise AudioValidationError(f"Unsupported audio content type '{normalized_ct}'.")

    # Basic header integrity check
    header = raw_bytes[:16]
    expected_sigs = MAGIC_HEADERS.get(ext, [])
    if ext == ".m4a":
        if b"ftyp" not in header:
            raise AudioValidationError("Corrupted or invalid M4A audio file.")
    elif expected_sigs:
        if not any(header.startswith(sig) for sig in expected_sigs):
            raise AudioValidationError(f"Corrupted or invalid {ext.upper()} audio file header.")

    stored_filename = f"{uuid.uuid4().hex}{ext}"
    storage_dir = Path(settings.AUDIO_STORAGE_PATH)
    target_path = storage_dir / stored_filename
    target_path.write_bytes(raw_bytes)

    duration: Optional[float] = None
    sample_rate: Optional[int] = None
    if ext == ".wav":
        duration, sample_rate = _probe_wav(target_path)
        if duration is None:
            target_path.unlink(missing_ok=True)
            raise AudioValidationError("Corrupted WAV audio file; unable to parse WAV frames.")
        if duration <= 0.0:
            target_path.unlink(missing_ok=True)
            raise AudioValidationError("WAV audio recording has zero duration.")
    else:
        duration, sample_rate = _probe_ffprobe(target_path)
        # If ffprobe is not available, estimate gently only if >0 bytes
        if duration is None and _has_ffmpeg() is False:
            duration = round(max(1.0, len(raw_bytes) / 16000.0), 2)

    if duration is not None and duration > settings.MAX_AUDIO_DURATION_SECONDS:
        target_path.unlink(missing_ok=True)
        raise AudioValidationError(
            f"Audio duration ({duration}s) exceeds maximum limit of {settings.MAX_AUDIO_DURATION_SECONDS}s."
        )

    checksum = hashlib.sha256(raw_bytes).hexdigest()

    return SavedAudioInfo(
        stored_filename=stored_filename,
        storage_path=str(target_path),
        file_size_bytes=len(raw_bytes),
        duration_seconds=duration,
        sample_rate=sample_rate or 16000,
        checksum_sha256=checksum,
    )


def convert_to_wav_16k(input_path: str) -> Optional[str]:
    """Convert audio to mono 16kHz WAV for Whisper when FFmpeg is installed."""
    if not _has_ffmpeg():
        return input_path if input_path.lower().endswith(".wav") else None

    src = Path(input_path)
    out = src.with_suffix(".16k.wav")
    try:
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(src),
            "-ar",
            "16000",
            "-ac",
            "1",
            "-c:a",
            "pcm_s16le",
            str(out),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if res.returncode == 0 and out.exists():
            return str(out)
    except Exception:
        pass
    return None
