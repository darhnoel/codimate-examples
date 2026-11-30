"""How a deck looks: Inter on white or black, one accent, an Apple-keynote type
scale, and words laid out by measure so every line sits where it should.

A Japanese deck (``use("ja")``) is set in Noto Sans JP, without spaces: its text
breaks between characters, never inside a run of Latin letters or digits, and never
before closing punctuation.

A Khmer deck (``use("km")``) is set in Noto Sans Khmer. Khmer puts no space between
words; a space in Khmer is a pause between phrases, and stays as written. A line
breaks at a space or at a word mark (U+200B ZERO WIDTH SPACE, put in once at
authoring time by a segmenter, as ``physics/archimedes/segment.py`` does), never
inside a word. A phrase with no marks that is wider than the line breaks between
letter clusters, never inside one."""

from __future__ import annotations

from dataclasses import dataclass

import re

import codimate as cm

from .. import FONTS

REGULAR = str(FONTS / "Inter-Regular.otf")
MEDIUM = str(FONTS / "Inter-Medium.otf")
BOLD = str(FONTS / "Inter-Bold.otf")
JAPANESE_FONTS = {
    REGULAR: str(FONTS / "NotoSansJP-Regular.otf"),
    MEDIUM: str(FONTS / "NotoSansJP-Medium.otf"),
    BOLD: str(FONTS / "NotoSansJP-Bold.otf"),
}
KHMER_FONTS = {
    REGULAR: str(FONTS / "NotoSansKhmer-Regular.ttf"),
    MEDIUM: str(FONTS / "NotoSansKhmer-Regular.ttf"),  # there is no Medium cut
    BOLD: str(FONTS / "NotoSansKhmer-Bold.ttf"),
}
LANGUAGES = {"en": {}, "ja": JAPANESE_FONTS, "km": KHMER_FONTS}
_faces: dict = {}  # the fonts the deck's language swaps in
_language = ["en"]  # the deck's language, set by use()
ZWSP = "\u200b"  # a Khmer word mark
KHMER = re.compile("[\u1780-\u17ff\u19e0-\u19ff]")  # a Khmer letter, sign or symbol
LATIN = r"[A-Za-z0-9%#_+\-/.,:']+"
TOKENS = {  # a language without spaces, cut into the pieces a line may break between
    "ja": re.compile(rf"\*|{LATIN}|\s|."),
    "km": re.compile(
        rf"\*|{LATIN}|\s|{ZWSP}|[\u1780-\u17ff\u19e0-\u19ff\u200c\u200d]+|."
    ),
}
# A Khmer letter cluster: a consonant or an independent vowel, with the subscripts
# (coeng and a consonant) and the signs written on it; anything else is one letter.
CLUSTER = re.compile(
    r"[\u1780-\u17b3](?:\u17d2[\u1780-\u17b3]|[\u17b4-\u17d1\u17d3\u17dd\u200c\u200d])*"
    r"|.",
    re.S,
)
# Never begins a line: closing punctuation, Japanese and Khmer.
NO_START = set("、。，．・：；？！ー…」』）〕］｝〉》%)]}!?.,។៕៖ៗ")


def use(language: str) -> None:
    """Set the deck's language: "en" is Inter; "ja" is Noto Sans JP and "km" is
    Noto Sans Khmer, both without spaces between words."""
    if language not in LANGUAGES:
        raise ValueError(f"no deck language {language!r}; use one of {list(LANGUAGES)}")
    _faces.clear()
    _faces.update(LANGUAGES[language])
    _language[0] = language


def face(font: str, text: str = None) -> str:
    """The font to set ``text`` in, for the deck's language. Noto Sans Khmer has
    no Latin letters, so in a Khmer deck a piece with no Khmer in it stays Inter."""
    if text is not None and _language[0] == "km" and not KHMER.search(text):
        return font
    return _faces.get(font, font)


def gap() -> str:
    """What goes between words: a space, or nothing in Japanese and Khmer."""
    return "" if _faces else " "

WIDTH, HEIGHT = 1920, 1080
CENTRE = (WIDTH / 2, HEIGHT / 2)
MEASURE = 1500  # the widest a line of text may run


@dataclass(frozen=True)
class Theme:
    page: str
    ink: str
    accent: str
    muted: str
    line: str


THEMES = {
    "light": Theme("#ffffff", "#1d1d1f", "#0071e3", "#86868b", "#d2d2d7"),
    "dark": Theme("#000000", "#f5f5f7", "#2997ff", "#86868b", "#424245"),
}


def theme_name(theme: Theme) -> str:
    """Which of the two themes ``theme`` is: "dark" or "light"."""
    return "dark" if theme.page == THEMES["dark"].page else "light"


@dataclass(frozen=True)
class Type:
    size: float
    font: str = BOLD
    role: str = "ink"
    leading: float = 1.18


# The scale, largest first. Big and few: a slide says one thing.
HUGE = Type(220)  # a big number
TITLE = Type(112)
STATEMENT = Type(92)
HEAD = Type(68)
QUOTE = Type(60, MEDIUM, leading=1.3)
MARK = Type(200, BOLD, "accent", leading=1.0)  # a quotation's opening mark
ITEM = Type(52, MEDIUM, leading=1.3)  # a point on a list
BODY = Type(44, MEDIUM, "muted", leading=1.35)
SMALL = Type(36, MEDIUM, "muted")


def runs(text: str) -> list:
    """``text`` as ``(word, accented)`` pairs: ``*two systems*`` is accented.
    In Japanese a "word" is a character, or a run of Latin letters and digits; in
    Khmer it runs from one word mark or space to the next. A space between Japanese
    or Khmer phrases is a word of its own.
    Stars mark an accent only in pairs: a lone one, as in ``int *p``, is text."""
    out, accent = [], False
    tokens = TOKENS.get(_language[0])
    if tokens:
        pieces = [p for p in tokens.findall(text.strip()) if p != ZWSP]
    if (text.count("*") - text.count("\\*")) % 2:
        return [(piece, False) for piece in (pieces if tokens else text.split())]
    if tokens:
        for piece in pieces:
            if piece == "*":
                accent = not accent
            else:
                out.append((piece, accent))
        return out
    for word in text.split():
        start = word.startswith("*")
        end = word.rstrip(".,;:!?\"'”)").endswith("*")
        bare = word.replace("*", "")
        accent = accent or start
        out.append((bare, accent))
        if end:
            accent = False
    return out


def wrap(text: str, kind: Type, width: float = MEASURE) -> list:
    """Lines of ``(word, accented)`` pairs, no line wider than ``width``."""
    lines, line = [], []
    for word, accent in _fit(runs(text), kind, width):
        wide = _wide([w for w, _ in line] + [word], kind) > width
        if line and wide and word not in NO_START:
            lines.append(_trim(line))
            line = []
        if line or not word.isspace():  # a line never starts with a space
            line.append((word, accent))
    if line:
        lines.append(_trim(line))
    return _balance(lines, kind, width)


def measured(text: str, kind: Type) -> float:
    """How wide ``text`` runs on one line, set as ``write`` sets it."""
    return _wide([word for word, _ in runs(text)], kind)


def _wide(words, kind) -> float:
    """How wide ``words`` run side by side: one string with spaces, or (in a
    language without them) each piece in its own face, as ``write`` sets them."""
    if not _faces:
        return cm.measure(" ".join(words), kind.size, kind.font)[0]
    return sum(cm.measure(w, kind.size, face(kind.font, w))[0] for w in words)


def _fit(pieces, kind, width):
    """Khmer pieces as a line may break them: a phrase with no word marks that is
    wider than the line, cut between its letter clusters."""
    if _language[0] != "km":
        return pieces
    out = []
    for word, accent in pieces:
        if _wide([word], kind) > width:
            out.extend((cluster, accent) for cluster in CLUSTER.findall(word))
        else:
            out.append((word, accent))
    return out


def _trim(line):
    """A line without the spaces it ends on, so it centres on its words."""
    while line and line[-1][0].isspace():
        line = line[:-1]
    return line


def _balance(lines, kind, width):
    """Move words down until the last line is no lonely word: "the / ball?"
    reads badly, "How much is / the ball?" does not."""

    while len(lines) > 1 and len(lines[-1]) < 2 and len(lines[-2]) > 2 and not _faces:
        moved = lines[-2][-1:] + lines[-1]
        if _wide([w for w, _ in moved], kind) > width:
            break
        lines = lines[:-2] + [lines[-2][:-1], moved]
    return lines


def height(text: str, kind: Type, width: float = MEASURE) -> float:
    return len(wrap(text, kind, width)) * kind.size * kind.leading


@dataclass(frozen=True)
class Setting:
    """How a piece of text is set: its type, theme, measure and alignment."""

    kind: Type
    theme: Theme
    width: float = MEASURE
    align: str = "centre"


def write(scene, key, text: str, setting: Setting, at):
    """``text`` set as ``setting`` says, its first line's centre at ``at`` (or
    its left edge, when aligned left), wrapped to the measure, accented words in
    the accent colour. Each word is its own shape, so a phrase can be coloured."""
    kind, theme = setting.kind, setting.theme
    x, y = at
    pair = cm.measure("a a", kind.size, kind.font)[0]
    space = 0.0 if _faces else pair - cm.measure("aa", kind.size, kind.font)[0]
    for row, line in enumerate(wrap(text, kind, setting.width)):
        fonts = [face(kind.font, word) for word, _ in line]
        widths = [cm.measure(w, kind.size, f)[0] for (w, _), f in zip(line, fonts)]
        total = sum(widths) + space * (len(line) - 1)
        left = x - total / 2 if setting.align == "centre" else x
        for k, ((word, accent), w) in enumerate(zip(line, widths)):
            colour = theme.accent if accent else getattr(theme, kind.role)
            centre = (left + w / 2, y + row * kind.size * kind.leading)
            shape = scene.text(
                (key, row, k), word, size=kind.size, font=fonts[k], at=centre
            )
            shape.fill(colour)
            left += w + space
