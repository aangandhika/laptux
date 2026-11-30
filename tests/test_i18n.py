import os
import re
import tempfile
import unittest

from lenovo_control import i18n, paths


class TranslationTest(unittest.TestCase):
    def tearDown(self):
        i18n.setup("en")

    def test_po_parser_handles_multiline_and_fuzzy(self):
        content = (
            'msgid ""\nmsgstr "Content-Type: text/plain; charset=UTF-8\\n"\n\n'
            'msgid "Hello"\nmsgstr "Halo"\n\n'
            'msgid ""\n"Long "\n"text"\nmsgstr ""\n"Teks "\n"panjang \\"kutip\\""\n\n'
            '#, fuzzy\nmsgid "Maybe"\nmsgstr "Mungkin"\n\n'
            'msgid "Untranslated"\nmsgstr ""\n'
        )
        with tempfile.NamedTemporaryFile("w", suffix=".po", delete=False, encoding="utf-8") as handle:
            handle.write(content)
        try:
            messages = i18n.parse_po(handle.name)
        finally:
            os.unlink(handle.name)
        self.assertEqual(messages, {"Hello": "Halo", "Long text": 'Teks panjang "kutip"'})

    def test_indonesian_loads(self):
        self.assertEqual(i18n.setup("id"), "id")
        self.assertEqual(i18n._("Conservation mode"), "Mode Konservasi")
        self.assertEqual(i18n._("not a known string"), "not a known string")

    def test_locale_detection(self):
        old = dict(os.environ)
        try:
            os.environ.pop("LANGUAGE", None)
            os.environ.pop("LC_ALL", None)
            os.environ.pop("LC_MESSAGES", None)
            os.environ["LANG"] = "id_ID.UTF-8"
            self.assertEqual(i18n.setup("system"), "id")
            os.environ["LANG"] = "de_DE.UTF-8"
            self.assertEqual(i18n.setup("system"), "en")
        finally:
            os.environ.clear()
            os.environ.update(old)

    def test_every_translation_keeps_placeholders(self):
        for name in os.listdir(paths.PO_DIR):
            if not name.endswith(".po"):
                continue
            for msgid, msgstr in i18n.parse_po(os.path.join(paths.PO_DIR, name)).items():
                self.assertEqual(sorted(re.findall(r"\{[^}]*\}", msgid)), sorted(re.findall(r"\{[^}]*\}", msgstr)),
                                 f"{name}: {msgid!r}")


if __name__ == "__main__":
    unittest.main()
