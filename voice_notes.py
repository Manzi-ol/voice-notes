#!/usr/bin/env python3
"""Build structured notes from text transcripts and WAV recordings.

Project #53 - Manzi's 100 GitHub Projects Roadmap
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
import uuid
import wave
from datetime import datetime, timezone
from pathlib import Path

SUPPORTED = {".txt", ".wav"}


def wav_info(path):
    """Return duration and format details for a WAV file."""
    try:
        with wave.open(str(path), "rb") as handle:
            frames = handle.getnframes()
            rate = handle.getframerate()
            channels = handle.getnchannels()
            width = handle.getsampwidth()
    except (wave.Error, EOFError) as error:
        raise ValueError("Not a readable WAV file: " + str(error))
    duration = round(frames / rate, 3) if rate else 0.0
    return {
        "duration_seconds": duration,
        "sample_rate": rate,
        "channels": channels,
        "sample_width": width,
        "frames": frames,
    }


def read_transcript(path):
    return Path(path).read_text(encoding="utf-8-sig").strip()


def transcribe_audio(path):
    """Transcribe with an OpenAI-compatible endpoint, or return None offline."""
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return None
    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.environ.get("OPENAI_TRANSCRIBE_MODEL", "whisper-1")
    boundary = "----voicenotes" + uuid.uuid4().hex
    file_bytes = Path(path).read_bytes()
    parts = []
    parts.append(("--" + boundary + "\r\n").encode())
    parts.append(
        ('Content-Disposition: form-data; name="model"\r\n\r\n' + model + "\r\n").encode()
    )
    parts.append(("--" + boundary + "\r\n").encode())
    parts.append(
        (
            'Content-Disposition: form-data; name="file"; filename="'
            + Path(path).name
            + '"\r\nContent-Type: audio/wav\r\n\r\n'
        ).encode()
    )
    parts.append(file_bytes)
    parts.append(("\r\n--" + boundary + "--\r\n").encode())
    body = b"".join(parts)
    request = urllib.request.Request(
        base + "/audio/transcriptions",
        data=body,
        headers={
            "Authorization": "Bearer " + api_key,
            "Content-Type": "multipart/form-data; boundary=" + boundary,
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            payload = json.loads(response.read().decode("utf-8"))
        return str(payload.get("text", "")).strip() or None
    except Exception:
        return None


def make_note(path, transcript=None, title=None):
    """Create a note dict from a .txt or .wav file."""
    path = Path(path)
    if not path.exists():
        raise ValueError("File not found: " + str(path))
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED:
        raise ValueError("Unsupported file type '" + suffix + "'. Use .txt or .wav.")

    duration = None
    text = ""
    if suffix == ".txt":
        kind = "text"
        text = read_transcript(path)
    else:
        kind = "audio"
        duration = wav_info(path)["duration_seconds"]
        text = read_transcript(transcript) if transcript else ""
        if not text:
            text = transcribe_audio(path) or ""

    tags = [kind]
    tags.append("transcribed" if text else "needs-transcript")
    if duration is not None:
        tags.append("audio-metadata")

    return {
        "id": uuid.uuid4().hex[:8],
        "title": (title or path.stem.replace("_", " ").replace("-", " ").title()),
        "source": path.name,
        "kind": kind,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "duration_seconds": duration,
        "words": len(text.split()),
        "transcript": text,
        "tags": tags,
    }


def load_notes(store):
    path = Path(store)
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        raise ValueError("Note store is not valid JSON: " + str(store))
    return data if isinstance(data, list) else []


def save_notes(notes, store):
    Path(store).write_text(json.dumps(notes, indent=2) + "\n", encoding="utf-8")


def append_note(note, store):
    notes = load_notes(store)
    notes.append(note)
    save_notes(notes, store)
    return note


def build_parser():
    parser = argparse.ArgumentParser(description="Create notes from transcripts and WAV files.")
    parser.add_argument("files", nargs="*", help="One or more .txt or .wav files")
    parser.add_argument("--transcript", help="Transcript to attach to a WAV file")
    parser.add_argument("--title", help="Note title (default: file name)")
    parser.add_argument("--store", default="notes.json", help="JSON note store")
    parser.add_argument("--list", action="store_true", help="List stored notes")
    parser.add_argument("--json", action="store_true", help="Print full note JSON")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)

    if args.list:
        notes = load_notes(args.store)
        if not notes:
            print("No notes yet in " + args.store)
            return 0
        for note in notes:
            duration = note.get("duration_seconds")
            suffix = " (" + str(duration) + "s)" if duration is not None else ""
            print(note["id"] + "  " + note["title"] + suffix + "  " + str(note["words"]) + " words")
        return 0

    if not args.files:
        print("Give me a .txt or .wav file, or use --list.", file=sys.stderr)
        return 2

    if len(args.files) > 1 and args.transcript:
        print("--transcript only applies to a single WAV file.", file=sys.stderr)
        return 2

    for name in args.files:
        try:
            note = make_note(name, args.transcript, args.title)
        except ValueError as error:
            print("Error: " + str(error), file=sys.stderr)
            return 1
        append_note(note, args.store)
        if args.json:
            print(json.dumps(note, indent=2))
        else:
            duration = note["duration_seconds"]
            extra = " | " + str(duration) + "s" if duration is not None else ""
            print("Saved " + note["id"] + ": " + note["title"] + extra + " | " + str(note["words"]) + " words")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())