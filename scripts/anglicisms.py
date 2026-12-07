"""NORI v2.2: anglicism detector for Norwegian (Bokmål and Nynorsk).

Counts four kinds of English interference in running text:

  loan      English loanwords where an established Norwegian word exists
            ("deadline" -> frist, "feedback" -> tilbakemelding)
  calque    phrases translated word for word from English
            ("når det kommer til", "spille en avgjørende rolle",
             "jeg håper denne e-posten finner deg vel")
  ortho     English orthography and typography: apostrophe genitive
            ("Ola's"), capitalised weekdays and months mid-sentence,
            English quotation marks, decimal point and thousands comma
  order     English word order in subordinate clauses: the sentence adverb
            after the finite verb ("at han kommer ikke" for
            "at han ikke kommer")

The detector is deliberately conservative. Words that Norwegian has fully
adopted (team, chat, e-post, jobb, weekend, design) are not counted, and
every pattern is anchored on word boundaries. It is a diagnostic: it is
reported next to the five NORI axes and does not change the NORI score, so
v2.1 scores stay comparable.

All counts are normalised per 1000 words.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# --------------------------------------------------------------------------
# Loanwords. Key: English stem as it appears in Norwegian text. Value: the
# Norwegian alternatives (for reports and the NORI-A pairs). A loan matches
# the stem plus an optional Norwegian or English inflection.
# --------------------------------------------------------------------------
LOANWORDS: dict[str, str] = {
    "deadline": "frist",
    "feedback": "tilbakemelding",
    "meeting": "møte",
    "workshop": "arbeidsmøte, verksted",
    "mindset": "tankesett, innstilling",
    "insight": "innsikt",
    "skills": "ferdigheter",
    "approach": "tilnærming, framgangsmåte",
    "performance": "ytelse, prestasjon",
    "update": "oppdatering",
    "issue": "problem, sak",
    "stakeholder": "interessent, berørt part",
    "onboarding": "opplæring, mottak",
    "boost": "løft, styrke",
    "challenge": "utfordring",
    "basically": "i bunn og grunn",
    "literally": "bokstavelig talt",
    "actually": "faktisk",
    "anyway": "uansett",
    "random": "tilfeldig",
    "awkward": "pinlig, keitete",
    "nice": "fin, hyggelig",
    "sorry": "beklager, unnskyld",
    "random": "tilfeldig",
    "highlight": "høydepunkt",
    "key takeaway": "hovedpoeng",
    "takeaway": "lærdom, hovedpoeng",
    "best practice": "beste praksis",
    "use case": "bruksområde",
    "roadmap": "veikart, plan",
    "timeline": "tidslinje, tidsplan",
    "budget": "budsjett",
    "focus": "fokus",
    "leadership": "lederskap, ledelse",
    "community": "fellesskap, miljø",
    "content": "innhold",
    "storytelling": "historiefortelling",
    "engagement": "engasjement",
    "awareness": "bevissthet, oppmerksomhet",
    "follow-up": "oppfølging",
    "followup": "oppfølging",
    "kickoff": "oppstart",
    "kick-off": "oppstart",
    "brainstorm": "idémyldring",
    "deal": "avtale",
    "win-win": "vinn-vinn",
    "trade-off": "avveining",
    "tradeoff": "avveining",
    "framework": "rammeverk",
    "benchmark": "målestokk, referansemåling",
    "dashboard": "oversiktsside, kontrollpanel",
    "feature": "funksjon",
    "release": "utgivelse, lansering",
    "launch": "lansering",
    "headset": "hodesett",
    "smartphone": "smarttelefon",
    "safe space": "trygt rom",
    "gaming": "dataspilling",
    "hashtag": "emneknagg",
    "selfie": "egenbilde",
    "podcast": "podkast",
    "influencer": "påvirker",
    "lifestyle": "livsstil",
    # "skill" is left out: with Norwegian endings it collides with "skiller", "skillet" (to separate). "skills" covers the loan.
    "toolkit": "verktøykasse",
    "outcome": "resultat, utfall",
    "output": "resultat, utdata",
    "input": "innspill",
    "scope": "omfang",
    "target": "mål",
    "goal": "mål",
    "pipeline": "rørledning, prosess",
}
# The keys "budget" and "focus" are English spellings; Norwegian has
# budsjett and fokus. Matching is on the English spelling only.

# -n, -r, -ne cover stems that end in -e: deadline -> deadlinen, deadliner, deadlinene.
_INFL = r"(?:s|en|et|er|ene|a|ing|ingen|ed|n|r|ne)?"
LOAN_RE = re.compile(
    r"(?<![\wæøåÆØÅ-])(" + "|".join(sorted((re.escape(k) for k in LOANWORDS),
                                            key=len, reverse=True)) + r")" + _INFL +
    r"(?![\wæøåÆØÅ])", re.IGNORECASE)

# --------------------------------------------------------------------------
# Calques and translatese phrases. Each entry: (regex, English source,
# natural Norwegian). Bokmål and Nynorsk variants live in one pattern where
# the spelling differs.
# --------------------------------------------------------------------------
CALQUES: list[tuple[str, str, str]] = [
    (r"\bnår det kommer til\b", "when it comes to", "når det gjelder"),
    (r"\bnår det gjeld til\b", "when it comes to", "når det gjeld"),
    (r"\bspill(?:er|e|te|a)? en (?:avgjørende|nøkkel|viktig|sentral) rolle\b",
     "play a crucial role", "være avgjørende, ha mye å si"),
    (r"\bspel(?:ar|a|te)? ei (?:avgjerande|viktig|sentral) rolle\b",
     "play a crucial role", "vere avgjerande, ha mykje å seie"),
    (r"\bdet er verdt å (?:nevne|merke seg|notere)\b", "it's worth noting", "(stryk)"),
    (r"\bdet er viktig å merke seg\b", "it's important to note", "(stryk), merk at"),
    (r"\bdet er viktig å merke seg at\b", "it's important to note that", "merk at"),
    (r"\bdet er verdt å merke seg\b", "it's worth noting", "(stryk)"),
    (r"\bdet er verdt å nemne\b", "it's worth mentioning", "(stryk)"),
    (r"\bi dagens (?:samfunn|verden)\b", "in today's society/world", "nå til dags"),
    (r"\bi dagens (?:samfunn|verd)\b", "in today's society/world", "no til dags"),
    (r"\bpå slutten av dagen\b", "at the end of the day", "når alt kommer til alt"),
    (r"\bgjør(?:e)? en forskjell\b", "make a difference", "utgjøre en forskjell, bety noe"),
    (r"\bdykke(?:r)? (?:dypere )?(?:ned )?i\b", "delve into", "gå nærmere inn på"),
    (r"\bdykk(?:e|ar) (?:djupare )?(?:ned )?i\b", "delve into", "gå nærare inn på"),
    (r"\bjeg håper (?:denne e-posten|dette brevet) finner deg\b",
     "I hope this email finds you", "(stryk)"),
    (r"\beg håpar (?:denne e-posten|dette brevet) finn deg\b",
     "I hope this email finds you", "(stryk)"),
    (r"\bikke nøl med å (?:ta kontakt|kontakte)\b", "don't hesitate to contact",
     "ta gjerne kontakt"),
    (r"\bikkje nøl med å (?:ta kontakt|kontakte)\b", "don't hesitate to contact",
     "ta gjerne kontakt"),
    (r"\bpå (?:en )?daglig basis\b", "on a daily basis", "daglig"),
    (r"\bpå (?:ein )?dagleg basis\b", "on a daily basis", "dagleg"),
    (r"\bpå (?:en )?regelmessig basis\b", "on a regular basis", "jevnlig"),
    (r"\badresser(?:e|er|te|ar|a)? (?:et|ett|dette|disse|problemet|utfordringen|saken|"
     r"spørsmålet|eit|utfordringa|saka|spørsmålet)\b",
     "address (an issue)", "ta tak i, ta opp"),
    (r"\blever(?:e|er|te|ar|a)? på (?:målene|forventningene|løftene|måla|forventningane)\b",
     "deliver on", "innfri, nå"),
    (r"\bta (?:en|ein) titt på\b", "take a look at", "se på, kikke på"),
    (r"\bsjekk(?:e|er|a)? ut\b", "check out", "se på, prøve"),
    (r"\bhvilket betyr at\b", "which means that", "og det betyr at, slik at"),
    (r"\bi bunn og grunn er det\b", "basically it is", "(ok, men ofte LLM-preget)"),
    (r"\bfor å oppsummere\b", "to summarize", "kort sagt, alt i alt"),
    (r"\btil syvende og sist\b", "ultimately", "(ok i norsk; LLM-overbruk)"),
    (r"\bavslutningsvis kan (?:det|man) sies\b", "in conclusion it can be said", "(stryk)"),
    (r"\bi en verden (?:der|hvor)\b", "in a world where", "(stryk), nå som"),
    (r"\bi ei verd (?:der|kor)\b", "in a world where", "(stryk), no som"),
    (r"\bhar en god dag\b", "have a good day", "ha en fin dag"),
    (r"\bgi(?:r)? mening\b", "makes sense", "henge på greip, være fornuftig"),
    (r"\bgjer meining\b", "makes sense", "henge på greip"),
    (r"\bgjør(?:e)? sense\b", "makes sense", "henge på greip"),
    (r"\bet must\b", "a must", "et krav, nødvendig"),
    (r"\bpå samme side\b", "on the same page", "enige"),
    (r"\bstå(?:r)? opp for\b", "stand up for", "forsvare, stå på for"),
    (r"\btenke(?:r)? utenfor boksen\b", "think outside the box", "tenke nytt"),
    (r"\bstore sko å fylle\b", "big shoes to fill", "(ok, etablert)"),
    (r"\bganske mye\b(?= (?:alt|hele|det samme))", "pretty much", "nesten"),
    (r"\bmer eller mindre\b(?= umulig)", "more or less impossible", "nesten umulig"),
    (r"\bi forhold til\b", "in relation to (overuse)", "om, med tanke på"),
    (r"\bbasert på\b", "based on (overuse)", "ut fra, på grunnlag av"),
    (r"\bfokuser(?:e|er|te)? på\b", "focus on", "konsentrere seg om, legge vekt på"),
    (r"\bden nye normalen\b", "the new normal", "(stryk)"),
    (r"\bom ikke annet\b(?= så)", "if nothing else", "(ok)"),
]
# Phrases that are fully established in Norwegian are marked "(ok ...)" in the
# third field. They are matched for the report but do not count towards the
# density (see WEIGHTED_CALQUES).
WEIGHTED_CALQUES = [(re.compile(p, re.IGNORECASE), en, no)
                    for p, en, no in CALQUES if not no.startswith("(ok")]

# Overused-but-correct phrases ("i forhold til", "basert på", "fokusere på")
# count at half weight: they are anglicisms in style, not in grammar.
_HALF = {r"\bi forhold til\b", r"\bbasert på\b", r"\bfokuser(?:e|er|te)? på\b"}
CALQUE_WEIGHTS = [0.5 if p in _HALF else 1.0
                  for p, en, no in CALQUES if not no.startswith("(ok")]

# --------------------------------------------------------------------------
# Orthography and typography.
# --------------------------------------------------------------------------
WEEKDAYS = ("mandag|tirsdag|onsdag|torsdag|fredag|lørdag|søndag|"
            "måndag|tysdag|laurdag|sundag")
MONTHS = ("januar|februar|mars|april|mai|juni|juli|august|september|"
          "oktober|november|desember")
ORTHO: list[tuple[str, str]] = [
    # Apostrophe genitive on a capitalised name: "Ola's", "Norges's".
    (r"\b[A-ZÆØÅ][a-zæøå]+'s\b", "apostrophe genitive"),
    # Weekday or month capitalised mid-sentence (not after . ! ? : or line start).
    (r"(?<=[a-zæøå,;] )(?:" + "|".join(w.capitalize() for w in
                                       (WEEKDAYS + "|" + MONTHS).split("|")) + r")\b",
     "capitalised weekday/month"),
    # English curly quotes instead of « » (straight quotes are left alone).
    (r"[“”]", "English quotation marks"),
    # Decimal point in a number with a unit: "3.5 prosent", "2.75 kroner".
    (r"\b\d+\.\d+ (?:prosent|kroner|millioner|milliarder|meter|kilo|timer|år)\b",
     "decimal point"),
    # Thousands comma: "1,000", "25,000 kroner".
    (r"\b\d{1,3},\d{3}\b(?!,\d)", "thousands comma"),
    # Percent sign glued to an English-style number "50%" is accepted in nb; skip.
    # "Mr." / "Mrs." / "Ms."
    (r"\b(?:Mr|Mrs|Ms)\.\s", "English title"),
]
ORTHO_RE = [(re.compile(p), name) for p, name in ORTHO]

# --------------------------------------------------------------------------
# Word order: sentence adverb after the finite verb in a subordinate clause.
# "... at han kommer ikke", "... som vi har ikke". Norwegian puts the adverb
# before the finite verb in subordinate clauses. "fordi" and "for" are left
# out because main-clause order after them is accepted in speech-like prose.
# --------------------------------------------------------------------------
_SUBJ = (r"(?:jeg|eg|du|han|hun|ho|vi|me|dere|de|dei|den|det|man|ein|en|"
         r"[A-ZÆØÅ][a-zæøå]+)")
# Finite verb: a closed list of frequent finite forms plus open-class present
# (-er, -ar) and weak past (-te, -de). Weak past in -et/-a is left out on
# purpose: it collides with definite nouns ("at det huset aldri ...").
_FIN = (r"(?:er|var|har|hadde|kan|vil|skal|må|bør|kunne|ville|skulle|måtte|burde|"
        r"gjør|gjorde|går|gikk|kom|kommer|får|fikk|blir|ble|vart|vert|veit|vet|"
        r"sa|sier|seier|tok|tar|ser|såg|så|liker|likar|trenger|treng|"
        r"[a-zæøå]{2,}(?:er|ar|te|de))")
_ADV = r"(?:ikke|ikkje|aldri|alltid|også|òg|ofte|sjelden|bare|berre|kanskje)"
ORDER_RE = re.compile(
    r"\b(?:at|som|om|hvis|viss|dersom|når|da|selv om|sjølv om|mens|før|etter at|"
    r"slik at|så at)\s+" + _SUBJ + r"\s+(?:" + _FIN + r")\s+" + _ADV + r"\b",
    re.IGNORECASE)
# "som" as subject relative ("som er ikke") is excluded: the regex requires a
# subject between the subordinator and the verb.

WORD_RE = re.compile(r"[\wÀ-ɏ]+", re.UNICODE)


@dataclass
class AnglicismCounts:
    n_words: int = 0
    loan: int = 0
    calque: float = 0.0
    ortho: int = 0
    order: int = 0
    hits: list = field(default_factory=list)

    def per_1k(self, x: float) -> float:
        return 1000.0 * x / self.n_words if self.n_words else 0.0

    @property
    def total(self) -> float:
        return self.loan + self.calque + self.ortho + self.order

    def as_dict(self) -> dict:
        return {
            "n_words": self.n_words,
            "loan_per_1k": round(self.per_1k(self.loan), 3),
            "calque_per_1k": round(self.per_1k(self.calque), 3),
            "ortho_per_1k": round(self.per_1k(self.ortho), 3),
            "order_per_1k": round(self.per_1k(self.order), 3),
            "anglicism_per_1k": round(self.per_1k(self.total), 3),
        }


def count(text: str, keep_hits: bool = False) -> AnglicismCounts:
    c = AnglicismCounts(n_words=len(WORD_RE.findall(text)))
    for m in LOAN_RE.finditer(text):
        c.loan += 1
        if keep_hits:
            c.hits.append(("loan", m.group(0)))
    for (rx, en, no), w in zip(WEIGHTED_CALQUES, CALQUE_WEIGHTS):
        for m in rx.finditer(text):
            c.calque += w
            if keep_hits:
                c.hits.append(("calque", m.group(0)))
    for rx, name in ORTHO_RE:
        for m in rx.finditer(text):
            c.ortho += 1
            if keep_hits:
                c.hits.append(("ortho:" + name, m.group(0)))
    for m in ORDER_RE.finditer(text):
        c.order += 1
        if keep_hits:
            c.hits.append(("order", m.group(0)))
    return c


def merge(counts: list[AnglicismCounts]) -> AnglicismCounts:
    out = AnglicismCounts()
    for c in counts:
        out.n_words += c.n_words
        out.loan += c.loan
        out.calque += c.calque
        out.ortho += c.ortho
        out.order += c.order
    return out


def score(model: AnglicismCounts, native: AnglicismCounts,
          tolerance_per_1k: float = 1.0) -> float:
    """[0, 1]: 1.0 when the model's anglicism density is at or below the
    native rate, falling smoothly as the excess grows. The tolerance is the
    excess (per 1000 words) at which the score halves."""
    excess = max(0.0, model.per_1k(model.total) - native.per_1k(native.total))
    return 1.0 / (1.0 + excess / tolerance_per_1k)
