"""Guards for cover.cls typography: TeX ligatures and Raleway-Medium bold.

Both failures compile cleanly, so nothing but the rendered PDF shows them:

- Every body-text command in cover.cls (\\lettercontent, \\closing, ...) and the
  itemize wrapper /apply puts around bullet lists select their font with a bare
  `\\fontspec[...]{Raleway-Medium}`. fontspec.cfg only enables TeX ligatures
  for \\rmfamily/\\sffamily, so without a global default `--` printed as two
  hyphens ("2--3 sentences" in the example letter itself), `---` as three, and
  ``quotes'' as backticks. verify_pdf.py and 05-cv-templates.md already assumed
  cover.cls produced en-dashes from `--`.
- Raleway-Medium has no bold face of its own, so \\textbf in a letter fell back
  to regular weight with only a "Font shape ... undefined" warning - including
  the bold run-in labels of cover_example.tex's bullet list.
"""
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
COVER_DIR = REPO / "cover_letters"
COVER_CLS = COVER_DIR / "cover.cls"
EXAMPLE_COVER = COVER_DIR / "cover_example.tex"
RALEWAY_DIR = COVER_DIR / "OpenFonts" / "fonts" / "raleway"

GLOBAL_LIGATURES = re.compile(r"^\\defaultfontfeatures\{[^}]*Ligatures\s*=\s*TeX[^}]*\}", re.MULTILINE)
RALEWAY_MEDIUM_DEFAULTS = re.compile(
    r"^\\defaultfontfeatures\[Raleway-Medium\]\{(?P<features>[^\n]*)\}\s*$", re.MULTILINE
)
# The first statement that loads a font. Defaults set after it do not apply to it.
FIRST_FONT_LOAD = re.compile(r"^[^%\n]*\\(?:setmainfont|setsansfont|fontspec)\b", re.MULTILINE)


def code_only(text):
    """Drop LaTeX comments so a commented-out line never satisfies a check."""
    return "\n".join(re.sub(r"(?<!\\)%.*", "", line) for line in text.splitlines())


class TestCoverClassLigatures(unittest.TestCase):
    def setUp(self):
        self.cls = code_only(COVER_CLS.read_text(encoding="utf-8"))

    def test_tex_ligatures_are_a_global_default(self):
        self.assertRegex(
            self.cls,
            GLOBAL_LIGATURES,
            "cover.cls must set \\defaultfontfeatures{Ligatures=TeX}: its body text uses "
            "bare \\fontspec calls, which fontspec.cfg leaves without TeX ligatures",
        )

    def test_ligature_default_precedes_every_font_load(self):
        ligatures = GLOBAL_LIGATURES.search(self.cls)
        first_load = FIRST_FONT_LOAD.search(self.cls)
        self.assertIsNotNone(ligatures)
        self.assertIsNotNone(first_load, "cover.cls loads no fonts - the regex is stale")
        self.assertLess(
            ligatures.start(),
            first_load.start(),
            "\\defaultfontfeatures only affects fonts loaded after it",
        )


class TestCoverClassRalewayBold(unittest.TestCase):
    def setUp(self):
        self.cls = code_only(COVER_CLS.read_text(encoding="utf-8"))
        self.defaults = RALEWAY_MEDIUM_DEFAULTS.search(self.cls)

    def test_raleway_medium_has_a_bold_face(self):
        self.assertIsNotNone(
            self.defaults,
            "cover.cls must give Raleway-Medium a bold face via "
            "\\defaultfontfeatures[Raleway-Medium]{BoldFont=...}; otherwise \\textbf "
            "in a cover letter renders at regular weight",
        )
        self.assertRegex(self.defaults.group("features"), r"\bBoldFont\s*=\s*Raleway-Bold\b")

    def test_mapped_bold_font_file_is_bundled(self):
        self.assertTrue(
            any(RALEWAY_DIR.glob("Raleway-Bold.*")),
            f"BoldFont=Raleway-Bold needs the font file under {RALEWAY_DIR.relative_to(REPO)}",
        )

    def test_defaults_precede_every_font_load(self):
        self.assertIsNotNone(self.defaults)
        first_load = FIRST_FONT_LOAD.search(self.cls)
        self.assertLess(self.defaults.start(), first_load.start())

    def test_example_letter_still_exercises_bold_in_the_bullet_wrapper(self):
        # The example's bold run-in labels are what the CI log check watches; if
        # they disappear, a regression of the mapping above goes unnoticed there.
        example = code_only(EXAMPLE_COVER.read_text(encoding="utf-8"))
        wrapper = re.search(
            r"\\fontspec\[Path = OpenFonts/fonts/raleway/\]\{Raleway-Medium\}.*?\\end\{itemize\}",
            example,
            re.DOTALL,
        )
        self.assertIsNotNone(wrapper, "cover_example.tex lost its Raleway-Medium itemize wrapper")
        self.assertIn("\\textbf", wrapper.group(0))


if __name__ == "__main__":
    unittest.main()
