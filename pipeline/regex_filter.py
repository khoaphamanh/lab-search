"""Step 1 of verify.py: sort out websites with regular expressions, without the AI.

excerpt() keeps the sentences that name one of the two services, with the sentences next to them. If it is empty, the
website is a sure "no". The words decide nothing else: whether a sentence is an offer is a question for the AI. It reads
the excerpt in step 2, which is cheaper than the whole website.
"""

import re
import textwrap

from build_data import clean

MAX_EXCERPT = 12_000  # letters per website. The most useful sentences come first, see excerpt()
LONG = 600  # longer paragraphs are split into sentences
NEAR = 3  # this many sentences away, a price or "without a referral" probably belongs to the blood test


def words(*patterns):
    return re.compile("|".join(patterns), re.IGNORECASE)


# Too many hits only cost a little money, a missing word can lose a provider
SCAN = words(
    r"\bi?de?xa\b|dual[- ]?(x|energ|röntgen)|absorptiometr",
    r"k(ö|oe)rper-?\s?(fett|zusammensetz|komposition|analyse)|(fett|muskel)-?(messung|anteil|masse|analyse)",
    r"body[- ]?(composition|fat|scan)|composition corporelle|composizione corporea",
)
BLOOD = words(
    r"blut-?\s?(test|untersuch|analy|abnahme|entnahme|bild|wert|check|probe|labor|panel)|blut (ab|ent)(ge)?nehmen",
    r"labor-?\s?(test|wert|untersuch|analy|parameter|leistung|diagnost|paket|profil|medizin|check|auftrag)|direktlabor",
    r"blood[- ]?(test|draw|work|panel|sampl|analys|count)|lab(oratory)?[- ]tests?\b",
    r"prises? de sang|analyses? (de sang|sanguine)|(prelievo|analisi|esami?) del sangue",
)
SELF_PAY = words(
    r"selbst-?\s?(zahl|bezahl|auftrag|bestimm|kosten)|privat-?\s?(leistung|preis|tarif|person|labor|zahl|bezahl)",
    r"(ohne|keine?|weder|without|no|sans)\b.{0,40}(überweis|zuweis|rezept|verordn|anordn|referral|ordonnance)",
    r"\bigel\b|individuelle gesundheitsleistung|wunsch|self[- ]?pay|walk-?in",
)


def pieces(text):
    """The lines of a page. A long line is split into its sentences."""
    for line in map(clean, text.split("\n")):
        for part in [line] if len(line) <= LONG else re.split(r"(?<=[.!?]) ", line):
            yield from textwrap.wrap(part, LONG)


def useful(parts):
    """{position: rank} of the sentences to keep: 0 comes first."""
    blood = {n for n, part in enumerate(parts) if BLOOD.search(part)}
    self_pay = {n for n, part in enumerate(parts) if SELF_PAY.search(part)}
    ranks = dict.fromkeys(self_pay, 2) | dict.fromkeys(blood, 1)
    ranks |= {n: 0 for n in blood if self_pay.intersection(range(n - NEAR, n + NEAR + 1))}
    ranks |= {n: 0 for n in self_pay if blood.intersection(range(n - NEAR, n + NEAR + 1))}
    return ranks | {n: 0 for n, part in enumerate(parts) if SCAN.search(part)}


def excerpt(pages):
    """(text, is it complete?) with the sentences about the two services, or ("", True) if no page names one."""
    texts = [list(pieces(f"{page.get('title', '')}\n{page['text']}")) for page in pages]
    if not any(SCAN.search(part) or BLOOD.search(part) for parts in texts for part in parts):
        return "", True
    hits = [(rank, page, n) for page, parts in enumerate(texts) for n, rank in useful(parts).items()]
    kept, seen, length, complete = [set() for _ in pages], set(), 0, True
    for _, page, hit in sorted(hits):
        for n in range(max(hit - 1, 0), min(hit + 2, len(texts[page]))):
            part = texts[page][n]
            if part in seen:  # menus and footers are the same on every page
                continue
            if length + len(part) > MAX_EXCERPT:
                complete = False
                continue
            seen.add(part)
            kept[page].add(n)
            length += len(part)
    blocks = []
    for page, parts, chosen in zip(pages, texts, kept, strict=True):
        if chosen:
            lines = [("" if n - 1 in chosen or n == 0 else "… ") + parts[n] for n in sorted(chosen)]
            blocks.append("\n".join([f"=== {page['url']}", *lines]))
    return "\n\n".join(blocks), complete
