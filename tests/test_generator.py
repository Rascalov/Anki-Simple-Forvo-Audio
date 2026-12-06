# pyright: reportMissingImports=false
"""The deck run's per-note filling, with "Ignore cards with audio" on and off.

Uses the same aqt stub as the dialog tests (PyQt6 needed, skipped without).
The lookup and the download are faked, so no network is touched.
"""

import unittest

import _bootstrap  # noqa: F401  (registers the add-on as an importable package)

try:
    import test_deckbox  # noqa: F401  (installs the aqt stub)
except unittest.SkipTest:  # pragma: no cover
    raise

from forvo_addon import AnkiForvoAudioGenerator as generator_module  # noqa: E402
from forvo_addon.AnkiAudioTools import AnkiAudioTarget, AudioClearingOptions  # noqa: E402

RU = "Russian_ru"


class FakeAudio:
    def __init__(self, word):
        self.word = word
        self.link = "https://cdn.example/" + word + ".mp3"

    def getBucketFilename(self):
        return self.word + "-1.mp3"


class GeneratorTest(unittest.TestCase):
    def setUp(self):
        self.lookups = []
        self.saved = (generator_module.download_Audio, generator_module.getDefiniteConfigPath)
        generator_module.download_Audio = lambda *a, **k: True
        generator_module.getDefiniteConfigPath = lambda: "/media/"

    def tearDown(self):
        generator_module.download_Audio, generator_module.getDefiniteConfigPath = self.saved

    def lookup(self, value, language):
        self.lookups.append(value)
        return [FakeAudio(value)]

    def run_note(self, note, ignore, clear=AudioClearingOptions.NO_CLEAR):
        targets = [
            AnkiAudioTarget("Front", RU, "Audio"),
            AnkiAudioTarget("Back", RU, "BackAudio"),
        ]
        generator = generator_module.AnkiForvoAudioGenerator(
            targets, [], clear, ignoreFieldsWithAudio=ignore
        )
        generator.lookup = self.lookup
        generator.fallback = None
        generator.gapFiller = None
        return generator.addAudioToNote(note)

    def note(self, audio="", backAudio=""):
        return {"Front": "кот", "Audio": audio, "Back": "собака", "BackAudio": backAudio}

    def test_ignore_skips_a_field_that_has_audio_without_a_lookup(self):
        note = self.note(audio="[sound:old.mp3]")
        changed = self.run_note(note, ignore=True)
        self.assertTrue(changed)
        self.assertEqual(note["Audio"], "[sound:old.mp3]")
        self.assertEqual(note["BackAudio"], "[sound:собака-1.mp3]")
        self.assertEqual(self.lookups, ["собака"])

    def test_ignore_leaves_a_fully_voiced_note_untouched(self):
        note = self.note(audio="[sound:a.mp3]", backAudio="[sound:b.mp3]")
        self.assertFalse(self.run_note(note, ignore=True))
        self.assertEqual(self.lookups, [])

    def test_without_ignore_audio_is_appended(self):
        note = self.note(audio="[sound:old.mp3]")
        self.run_note(note, ignore=False)
        self.assertEqual(note["Audio"], "[sound:old.mp3][sound:кот-1.mp3]")

    def test_text_without_audio_is_not_ignored(self):
        note = self.note(audio="some text")
        self.run_note(note, ignore=True)
        self.assertEqual(note["Audio"], "some text[sound:кот-1.mp3]")


if __name__ == "__main__":
    unittest.main()
