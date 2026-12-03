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

    def test_translation_gates(self):
        """Merge gate: Indonesian must be complete. Release gate (--all): every catalog."""
        import contextlib
        import io

        from tools import extract_strings

        found = {"Hello": [], "Bye": []}
        both = 'msgid "Hello"\nmsgstr "x"\n\nmsgid "Bye"\nmsgstr "y"\n'
        hello_only = 'msgid "Hello"\nmsgstr "x"\n'
        with tempfile.TemporaryDirectory() as po_dir:
            def write(name, text):
                with open(os.path.join(po_dir, name), "w", encoding="utf-8") as handle:
                    handle.write(text)

            def gate(**kwargs):
                with contextlib.redirect_stdout(io.StringIO()):
                    return extract_strings.check(found, po_dir=po_dir, **kwargs)

            write("id.po", both)
            write("de.po", hello_only)
            self.assertEqual(gate(), 0)  # German is incomplete: reported, not blocking
            self.assertEqual(gate(require_all=True), 1)
            write("id.po", hello_only)
            self.assertEqual(gate(), 1)  # Indonesian is incomplete: blocking
            os.unlink(os.path.join(po_dir, "id.po"))
            self.assertEqual(gate(), 1)  # Indonesian missing entirely

    def test_indonesian_loads(self):
        self.assertEqual(i18n.setup("id"), "id")
        self.assertEqual(i18n._("Conservation mode"), "Mode Konservasi")
        self.assertEqual(i18n._("not a known string"), "not a known string")

    def test_default_is_english_whatever_the_system_locale(self):
        old = dict(os.environ)
        try:
            for var in ("LANGUAGE", "LC_ALL", "LC_MESSAGES"):
                os.environ.pop(var, None)
            os.environ["LANG"] = "id_ID.UTF-8"
            self.assertEqual(i18n.setup(None), "en")
            self.assertEqual(i18n._("Conservation mode"), "Conservation mode")
            # "system" is still available for scripts and follows the locale
            self.assertEqual(i18n.setup("system"), "id")
            os.environ["LANG"] = "sw_KE.UTF-8"
            self.assertEqual(i18n.setup("system"), "en")
        finally:
            os.environ.clear()
            os.environ.update(old)

    def test_language_codes(self):
        self.assertEqual(len(i18n.LANGUAGES), 17)
        self.assertEqual(next(iter(i18n.LANGUAGES)), "en")
        self.assertEqual(i18n.setup("zh"), "zh_CN")
        self.assertEqual(i18n.setup("pt_BR"), "pt")
        self.assertEqual(i18n.setup("xx"), "en")
        self.assertTrue(i18n.is_rtl("ar"))
        self.assertTrue(i18n.is_rtl("ur"))
        self.assertFalse(i18n.is_rtl("id"))

    def test_every_offered_language_has_a_translation(self):
        for code in i18n.LANGUAGES:
            if code == "en":
                continue
            self.assertTrue(os.path.exists(os.path.join(paths.PO_DIR, f"{code}.po")), code)
            self.assertEqual(i18n.setup(code), code)
            self.assertNotEqual(i18n._("Conservation mode"), "Conservation mode", code)

    def test_every_translation_keeps_placeholders(self):
        for name in os.listdir(paths.PO_DIR):
            if not name.endswith(".po"):
                continue
            for msgid, msgstr in i18n.parse_po(os.path.join(paths.PO_DIR, name)).items():
                self.assertEqual(sorted(re.findall(r"\{[^}]*\}", msgid)), sorted(re.findall(r"\{[^}]*\}", msgstr)),
                                 f"{name}: {msgid!r}")


if __name__ == "__main__":
    unittest.main()
