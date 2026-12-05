import json
import os
import tempfile
import unittest
import wave
from pathlib import Path
from unittest import mock

from voice_notes import (
    append_note,
    load_notes,
    main,
    make_note,
    transcribe_audio,
    wav_info,
)


def write_wav(path, seconds=1.0, rate=8000, channels=1):
    frames = int(seconds * rate)
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(channels)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(b"\x00\x00" * frames * channels)


class WavTests(unittest.TestCase):
    def test_reads_duration_and_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "clip.wav"
            write_wav(path, 1.5)
            info = wav_info(path)
            self.assertAlmostEqual(info["duration_seconds"], 1.5, places=2)
            self.assertEqual(info["sample_rate"], 8000)
            self.assertEqual(info["channels"], 1)

    def test_bad_wav_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "broken.wav"
            path.write_text("not audio", encoding="utf-8")
            with self.assertRaises(ValueError):
                wav_info(path)


class NoteTests(unittest.TestCase):
    def test_text_note(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "meeting_notes.txt"
            path.write_text("We shipped the planner. Next up is the deck.", encoding="utf-8")
            note = make_note(path)
            self.assertEqual(note["kind"], "text")
            self.assertEqual(note["words"], 9)
            self.assertIsNone(note["duration_seconds"])
            self.assertIn("transcribed", note["tags"])

    def test_wav_note_with_transcript(self):
        with tempfile.TemporaryDirectory() as tmp:
            wav = Path(tmp) / "standup.wav"
            text = Path(tmp) / "standup.txt"
            write_wav(wav, 2.0)
            text.write_text("Quick update from the team today", encoding="utf-8")
            note = make_note(wav, str(text))
            self.assertEqual(note["kind"], "audio")
            self.assertAlmostEqual(note["duration_seconds"], 2.0, places=2)
            self.assertEqual(note["words"], 6)
            self.assertEqual(note["title"], "Standup")

    def test_wav_note_without_key_needs_transcript(self):
        with tempfile.TemporaryDirectory() as tmp:
            wav = Path(tmp) / "memo.wav"
            write_wav(wav)
            with mock.patch.dict(os.environ, {}, clear=True):
                note = make_note(wav)
            self.assertIn("needs-transcript", note["tags"])
            self.assertEqual(note["words"], 0)

    def test_unsupported_type_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "audio.mp3"
            path.write_bytes(b"x")
            with self.assertRaises(ValueError):
                make_note(path)

    def test_transcribe_is_offline_safe(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(transcribe_audio("missing.wav"))


class StoreTests(unittest.TestCase):
    def test_append_and_load(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp) / "notes.json"
            source = Path(tmp) / "idea.txt"
            source.write_text("one two three", encoding="utf-8")
            note = make_note(source)
            append_note(note, store)
            append_note(make_note(source, title="Second"), store)
            notes = load_notes(store)
            self.assertEqual(len(notes), 2)
            self.assertEqual(notes[1]["title"], "Second")
            self.assertEqual(json.loads(store.read_text(encoding="utf-8"))[0]["id"], note["id"])

    def test_missing_store_is_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(load_notes(Path(tmp) / "none.json"), [])

    def test_cli_creates_and_lists(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp) / "notes.json"
            source = Path(tmp) / "voice_note.txt"
            source.write_text("remember the milk", encoding="utf-8")
            self.assertEqual(main([str(source), "--store", str(store)]), 0)
            self.assertEqual(len(load_notes(store)), 1)
            self.assertEqual(main(["--list", "--store", str(store)]), 0)

    def test_cli_rejects_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp) / "notes.json"
            self.assertEqual(main([str(Path(tmp) / "nope.txt"), "--store", str(store)]), 1)


if __name__ == "__main__":
    unittest.main()