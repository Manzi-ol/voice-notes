# Voice Notes

> Project #53 - [Manzi's 100 GitHub Projects Roadmap](https://github.com/Manzi-ol)

Turn a transcript or a WAV recording into a structured note: title, source,
duration, word count, tags and timestamp. WAV files are inspected with the
standard-library `wave` module, so no audio libraries are needed.

If `OPENAI_API_KEY` is set, WAV files without a transcript can be sent to an
OpenAI-compatible Whisper endpoint. Without a key everything still works and the
note is tagged `needs-transcript`.

## Features

- Reads `.txt` transcripts and `.wav` recordings
- Real duration, sample rate, channel and frame metadata via `wave`
- Notes stored as a JSON list you can append to and list
- Optional Whisper transcription (`whisper-1`) with no extra dependency
- Clear errors for unsupported file types
- Works fully offline

## Install

No third-party packages are required.

```bash
python voice_notes.py sample.txt --store notes.json
python voice_notes.py recording.wav --transcript recording.txt --store notes.json
python voice_notes.py recording.wav --store notes.json
python voice_notes.py --list --store notes.json
```

Use `--json` to print the note as JSON instead of a summary line.

## Optional transcription

```bash
set OPENAI_API_KEY=sk-...          # Windows
export OPENAI_API_KEY=sk-...       # macOS / Linux
python voice_notes.py meeting.wav --store notes.json
```

`OPENAI_BASE_URL` and `OPENAI_TRANSCRIBE_MODEL` override the defaults.

## Note shape

```json
{
  "id": "3f9c1a2b",
  "title": "Weekly Standup",
  "source": "weekly_standup.wav",
  "kind": "audio",
  "created_at": "2026-05-01T10:00:00+00:00",
  "duration_seconds": 12.5,
  "words": 84,
  "transcript": "...",
  "tags": ["audio", "transcribed"]
}
```

## Test

```bash
python -m unittest -v
```

Tests build a real one-second WAV in a temp directory; no network or API key is
used.

## Layout

| File | Purpose |
|------|---------|
| `voice_notes.py` | Metadata, notes, storage and CLI |
| `test_voice_notes.py` | Tests |

---

Built by [Manzi](https://github.com/Manzi-ol) - Phase 3: AI-Powered.