# Translating Lenovo Control

Lenovo Control uses standard gettext `.po` files in [`po/`](../po). English is the source language and the default; users pick another language under **Settings → Language**.

## Current languages

| Language | File | Direction |
|---|---|---|
| Bahasa Indonesia | `po/id.po` | LTR |
| 中文（简体） Chinese (Simplified) | `po/zh_CN.po` | LTR |
| हिन्दी Hindi | `po/hi.po` | LTR |
| Español Spanish | `po/es.po` | LTR |
| Français French | `po/fr.po` | LTR |
| العربية Arabic | `po/ar.po` | **RTL** |
| বাংলা Bengali | `po/bn.po` | LTR |
| Português Portuguese | `po/pt.po` | LTR |
| Русский Russian | `po/ru.po` | LTR |
| اردو Urdu | `po/ur.po` | **RTL** |
| Deutsch German | `po/de.po` | LTR |
| 日本語 Japanese | `po/ja.po` | LTR |
| Türkçe Turkish | `po/tr.po` | LTR |
| Tiếng Việt Vietnamese | `po/vi.po` | LTR |
| 한국어 Korean | `po/ko.po` | LTR |
| ไทย Thai | `po/th.po` | LTR |

The project keeps **one variant per language**. For example, there is no Malay next to Indonesian and no British English next to US English, so that the work isn't split.

## Improving an existing translation

1. Edit `po/<code>.po` with any text editor or a tool such as [Poedit](https://poedit.net/) or GNOME Translation Editor.
2. Run the app with your changes. No build step is needed:

   ```bash
   ./bin/lenovo-control --demo --lang <code>
   ./bin/lenovoctl --demo --lang <code> status
   ```

3. Run `make check`. It reports how complete every language is, and fails if a placeholder was changed or an Indonesian string is missing. `make check-release` also fails if any language is incomplete.
4. Open a pull request titled `i18n(<code>): …`.

## Rules for translators

- **Keep placeholders unchanged.** Text in braces, such as `{time}`, `{pct:.0f}` or `{id}`, must appear in the translation exactly as in the English text. You may move them within the sentence.
- **Don't translate product and technical names**: Lenovo, IdeaPad, Legion, ThinkPad, GNOME, NVIDIA, pkexec, fwupd, TLP, `charge_types`, command names, and anything in backticks.
- **Use the same terms Lenovo Vantage uses in your language** for Conservation mode and Rapid Charge, if you know them. Users recognise those names.
- **Keep it short.** Labels appear in buttons, switches and the tray menu.
- **Use your platform's usual tone.** Follow the conventions of GNOME or KDE in your language, for example a polite or informal address.
- **RTL languages** (Arabic, Urdu) are mirrored automatically. Write the text naturally; don't add direction marks unless something renders wrongly.

## Adding a new language

1. Regenerate the template with `make pot`.
2. Copy it with `cp po/lenovo-control.pot po/<code>.po`, then fill in the header (`Language:`, `Plural-Forms:`) and every `msgstr`.
3. Add the language, written in its own name, to `LANGUAGES` in [`lenovo_control/i18n.py`](../lenovo_control/i18n.py). If it is written right-to-left, add its code to `RTL_LANGUAGES` too.
4. Optional: translate `GenericName[<code>]` and `Comment[<code>]` in [`data/io.github.lenovocontrol.LenovoControl.desktop`](../data/io.github.lenovocontrol.LenovoControl.desktop), and the `<message xml:lang="<code>">` in [`data/polkit/io.github.lenovocontrol.policy.in`](../data/polkit/io.github.lenovocontrol.policy.in).
5. Run `make check` and open a pull request.

## For developers: adding new strings

- Wrap user-facing text in `_()`, or `N_()` for constants that are translated later.
- Use named placeholders with `.format()`, never string concatenation, so translators can reorder the words.
- Run `make pot` to update the template.
- Translate every new string into Indonesian (`po/id.po`) in the same pull request. CI fails if one is missing.
- Other languages may stay incomplete until a release, falling back to English. CI only reports their coverage. Before a release they must be complete (`make check-release`).
