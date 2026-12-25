"""Regex rules: does a provider offer the service, and which features does its website mention?

Every answer is "yes", "check" or "no" and comes with the sentence that proves it.
  yes    the website says so clearly
  check  there are signs, a person has to read the page or call
  no     no sign found
A feature that is not found is unknown, not "not offered".

in_region() answers a second question: does the website name an address in the city? Magazines and providers in other
cities write the same sentences, so a "yes" without such an address needs only a short look.
"""

import re
import unicodedata


def rx(pattern):
    return re.compile(pattern, re.I)


# --- DEXA body composition -------------------------------------------------------------------
DEXA = rx(r"\bi?DE?XA\b|dual[- ]energy|dual[- ]?(energie[- ]?)?röntgen[- ]?absorptiometrie|zwei-spektren")
BODY_COMPOSITION = rx(
    r"körper-?\s?fett|körper-?zusammensetzung|körper-?komposition|body[- ]?composition|body[- ]?fat"
    r"|fettmessung|fett-?\s?(/|&|und)\s?muskel|fettanteil|fettmasse|fat mass|ganzkörper-?(analyse|komposition)"
)
# "Die Ganzkörperfettmessung ... Die Untersuchung erfolgt mit der DXA-Methode": the device stands in the next sentence
DEXA_METHOD = rx(r"(erfolgt|gemessen|durchgeführt)[^.]{0,20}(mit|mittels|per)[^.]{0,15}\bDE?XA\b")
WHOLE_BODY = rx(r"ganz-?körper-?\s?(messung|scan|aufnahme|dxa|dexa)|ganzkörper\b|whole[- ]body")
OFFER = rx(r"bieten|biete ich|unserer praxis|€|\bCHF\b|\bEUR\b|\bFr\. ?\d")
# These pages explain things. What they say about a scan is not an offer: at most "check"
ARTICLE_URL = rx(
    r"/(blog|magazin|magazine|news|aktuelles|insights?|artikel|articles?|forum|symptome|ratgeber|glossar|glossary|lexikon"
    r"|podcast|wissen|knowledge|studien|kongress_programme|publikationen|journal|weekly)(/|$)"
)
# The page talks about the scan, but not (or not for everybody) as an offer
DEXA_BLOCK = rx(
    r"only as part of clinical|nur im rahmen (von |genehmigter )?(klinischer )?studien|ausschlie(ß|ss)lich in (klinischen )?studien"
    r"|bieten wir nicht an|nicht angeboten werden|(benötigen|brauchen) wir eine (ärztliche )?überweisung"
    r"|einen anbieter zu suchen|bei klinischer relevanz|misst die körperzusammensetzung nicht"
)
# The same sentence names another device: "DXA for the bones and a 3D scan for the body composition"
# "bioimpedance or DXA" offers both
OTHER_METHOD = rx(r"^(?!.*impedanz (oder|und) [^.]*\bDE?XA\b).*(\b3D\b|\bBIA\b|impedanz|\binbody\b)")

# --- Blood tests for self-payers -------------------------------------------------------------
LAB = rx(
    r"blut(untersuchung|entnahme|abnahme|test|analyse|bild|wert|probe)|labor-?(zuweisung|auftrag|parameter|untersuchung|diagnostik|test|analyse|wert|profil|leistung|paket|medizin)|direktlabor|analyse|gewünschten untersuchungen durchgeführt|\btests? buchen"
)
# Strong: people can order tests themselves
SELF_ORDER = rx(
    r"ohne (eine |ärztliche |vorherige |ihre )*(überweisung|zuweisung|arztbesuch|laborüberweisung)"
    r"|keine (ärztliche |arzt)?-?(überweisung|zuweisung)|kein arztbesuch|no referral|without (a |the )?(doctor.s )?referral"
    r"|selbst (zu )?(beauftrag|veranlass|bestell)|direkt bei uns zu beauftragen|für sich selbst (bestimmen|zu erhalten)"
    r"|direktlabor|wunschlabor|ohne medizinischen anlass|selbst-?zahl(er|end)(?!-?(leistung|sprechstunde))|selbst bezahlen wollen|untersuchungen ohne zuweisung"
    # Austria and Switzerland
    r"|(ohne|keine) ärztliche[nr]? (verordnung|anordnung|auftrag|verschreibung)|weder ein rezept noch"
    r"|privat verrechnet|privattarif|für private leistungen reicht|private (leistungspakete|untersuchungsblöcke)|leistung ist privat"
    r"|selbst-?auftrag|ohne (labor|arzt)auftrag|eigenständig[^.]{0,40}veranlassen|ohne (zuweisungs|überweisungs)schein"
    r"|(laborparameter|laborwerte|blutwerte) (selbst |individuell |einzeln )?(aus)?wählen|gewünschten? (laborparameter|labortests|untersuchungen durchgeführt)"
    r"|(inklusive|inkl\.):? blut(abnahme|entnahme)|blut(abnahme|entnahme) ohne beratung"
    r"|auf eigenen wunsch|walk-in[- ]labor|laboranalysen für (arztpraxen und )?privatpersonen|probenentnahme für privatpersonen"
    # "Test buchen. Wähle Standort und Termin, direkt online"
    r"|wähl(e|en sie) (deinen |ihren |einen )?(standort|termin)[^.]{0,50}online"
)
# Weak: words that doctors' price lists use too, and web shops for blood tests
SELF_PAY_WEAK = rx(
    r"\bIGeL\b|individuelle gesundheitsleistung|selbst-?zahler-?leistung|privatleistung|wunschleistung"
    r"|blutabnahme-?set|bluttests? (online )?(bestellen|kaufen)|labortests? (online )?buchen|test auswählen"
)
# The lab does not take self-payers (at the moment)
BLOOD_BLOCK = rx(
    r"keine? (termine?|untersuchungen|blutentnahmen?)[^.]{0,30}selbst-?zahler|nur mit (ärztlicher )?überweisung"
    r"|(benötigen|brauchen) (sie )?eine (gültige )?labor-?(zuweisung|überweisung)"
    r"|ohne ärztliche (verordnung|überweisung) (führen|machen|bieten) wir nicht"
)
BLOOD_DRAW = rx(
    r"blut-?(entnahme|abnahme)|proben(entnahme|gewinnung)|blut abnehmen|materialentnahme|probe (zu )?entnehmen|ohne voranmeldung bei uns vorbei"
)
ON_SITE = rx(
    r"bei uns|in unsere[mnr]|im labor|vor ort|termin|ambulanz|führen wir|standort|abnahmestation|medizinisches team|\d ?uhr\b|zzgl|zuzüglich|inklusive|partnerpraxis"
)

# These sentences are not about a blood test: "Ultraschall Schilddrüse", "Newsletter anmelden & 10 € sichern",
# "Schilddrüsenmedikamente erst nach der Abnahme nehmen", "Befund per Post (1,00 € Versandgebühr)"
NOT_BLOOD = rx(
    r"ultraschall|sono-?gra(ph|f)ie|elastogra|infusion|tastbefund|abtasten|gallenblase|\bBIA\b|\b3D\b|auftragswert|newsletter|gutschein|\bDNA\b|testdurchführung"
    r"|medikament|cholesterin-?(senker|synthese)|atemtest|versandgebühr|hausbesuch|zugabe von|ist wichtig für|glukosemessung|glukoseverlauf|\bDMP\b"
    r"|mokari|veranlasst werden dürfen|gehören nicht|gesetzliche(n kassen| versicherung)|ist ein lebenswichtig|unsere nieren|epicheck|pflaster"
)

# "Selbstzahler" for a scan or a treatment says nothing about blood tests
OTHER_EXAM = rx(
    r"\bMRT\b|\bCT\b|röntgen|radiolog|ultraschall|sono-?gra(ph|f)ie|knochendichte|\bDE?XA\b|vo.?max|spiro|biopsie|akupunktur"
    r"|infusion|botox|genetisch|erfahrungen & bewertungen"
)

FEATURES = {
    "dexa": {
        "visceral_fat": rx(r"^(?!.*korrelier).*(?P<word>vis[cz]eral\w*\s+(körper)?fett|visceral fat|bauchfett)"),
        "segmental": rx(
            r"segmental|(verteilung|anteile?)[^.]{0,60}(arme|beine|rumpf)|arme[^.]{0,20}beine[^.]{0,20}(rumpf|getrennt)"
            r"|fettmasse-verteilung|fettverteilung genau|verteilung des fettgewebes|körperzusammensetzung und -verteilung"
        ),
        "result_explained": rx(
            r"kompetente beratung|befundbesprechung|ärztliche einordnung|besprechen (wir )?(mit ihnen )?(die|ihre|den) (ergebnis|befund|messwert)"
            r"|befund besprechen wir|(ergebnisse|resultate),? erklärt|erklärt dir die (ergebnisse|resultate)|inklusive besprechung"
        ),
        "bone_density": rx(r"knochendichte|bone density"),
        "referral_needed": rx(
            r"(benötigen|brauchen|nur mit)[^.]{0,60}(überweisung|indikation)|(überweisung|indikation)[^.]{0,30}(erforderlich|notwendig)"
        ),
    },
    "blood": {
        "blood_count": rx(r"blutbild(?!ung)|hämatogramm"),
        # Not glucose as a sugar for a breath test, and not the enzyme glucose-6-phosphate dehydrogenase
        "blood_sugar": rx(
            r"hba1c|blutzucker|(?<!laktulose / )glu[ck]ose(?!-6|-? und sorbit)|\bogtt\b|(?<!schwangerschafts)diabetes-?\s?(check|untersuchung|profil|vorsorge|diagnostik)"
        ),
        "cholesterol": rx(
            r"cholesterin|blutfett|triglyc|triglyz|lipid-?(profil|status)|\bLDL\b|fettstoffwechsel-?check"
        ),
        # Capital letters: "Gpt/l" is a unit for blood cells, GPT is a liver value
        "liver": rx(
            r"leber(wert|enzym|profil|check|funktion)|\bleber\b(?! reguliert)|gamma-?\s?gt|\bGGT\b|(?-i:\bGPT\b)|(?-i:\bA[LS]AT\b)"
        ),
        "kidney": rx(r"(?<!neben)nieren?(wert|profil|check|funktion)|\bnieren?\b(?! leidet)|kreatinin|\beGFR\b"),
        "thyroid": rx(r"schilddrüse(?!n ?(operation|medikament))|\bTSH\b|\bfT[34]\b"),
        "vitamins_minerals": rx(r"vitamin|nährstoff|mineralstoff|spurenelement"),
        "iron": rx(r"\beisen\b(?! sie)|eisen(mangel|status|wert|haushalt)|ferritin|(?<!hämolytische )anämie"),
        "hormones": rx(
            r"(?<!parat)hormon(?!stoffwechsel|eller faktoren|ellen veränderungen)|testosteron|wechseljahr|östradiol|cortisol"
        ),
        "heart_risk": rx(
            r"herz\s?(/|-|–|und)?\s?kreislauf|kardiovaskulär|\blipoprotein\s?\(?a\b|\blp\s?\(a\)|homocystein|\bapo-?\s?b\b"
        ),
        "sport_check": rx(
            r"sport-?\s?(ler-?)?(check|profil|elite|performance|blutparameter)|check sportler|sportler/stoffwechsel|fitness-?(check|profil)"
            r"|block «sport»|^sport( & leistung)?$|vor einem größeren sportprogramm"
        ),
        "allergy": rx(
            r"(?<!bei )(?<!typ i )(?<!typ iv )allerg(i(?!eähnlich|epass|eausweis|eformen|sch)|olog|en-?spezifisch|ene )"
        ),
        "gluten": rx(r"gluten|zöliakie"),
        "sti": rx(r"\bHIV\b|chlamydien|geschlechtskrank|syphilis|\bST[ID]\b|sexuell übertragbar"),
        "prostate": rx(r"\bPSA\b|prostata(?!-?entzündung)"),
        "no_appointment": rx(
            r"^(?=.*(blut|labor|abnahme|vorbeikommen)).*(?P<word>ohne (vorherige |vorherigen )?(termin|voranmeldung)"
            r"|keine? termin(vereinbarung)? (ist )?(nötig|notwendig|erforderlich)|(benötigen|brauchen) sie keinen termin|terminfrei)"
        ),
        "price_public": rx(
            r"preisliste|(?<![\d.,])[1-9]\d*([.,]\d{2})?\s?(€|euro?\b|chf\b)|(€|\bEURO?\b|\bCHF\b|\bFr\.)\s?[1-9]\d*([.,]\d{2})?"
        ),
        "result_online": rx(
            r"^(?!.*(labgate|bitte keine|ärztesoftware|fragen zu|habe ich)).*(?P<word>(befund|ergebnis|resultat)[^.]{0,90}"
            r"(online|digital|(per|via) [\w -]{0,14}e?-?mail|befundportal|per app|(in der|über die|in meiner) [\w ]{0,8}app|im internet)"
            r"|online[^.]{0,30}(befund|ergebnis))"
        ),
        "medical_advice": rx(
            r"^(?!.*(ersetz|keine ärztliche beratung|exklusive)).*(?P<word>ärztliche beratung|(befund|ergebnis)besprechung|beraten wir sie"
            r"|ärztlich (ausgewertet|eingeordnet)|von fachärzt|ärztliche[sr]? (besprechung|abschlussgespräch)|besprechung der (resultate|werte|ergebnisse))"
        ),
    },
}


def clean(text):
    """Remove invisible hyphens and spaces: they split words such as Körper-zusammensetzung.
    Some websites write "ü" as "u" plus two dots: NFC makes one letter of it."""
    return unicodedata.normalize("NFC", re.sub("[\u00ad\u200b\u200c\u200d\ufeff]", "", text).replace("\u00a0", " "))


def sentences(pages):
    """(sentence, url) of all pages. Questions are dropped: 'Ohne Termin?' is not an answer."""
    result = []
    for page in pages:
        text = clean(page.get("title", "") + "\n" + page["text"])
        for sentence in re.split(r"(?<=[.!?])\s+|\n", text):
            sentence = sentence.strip()
            if len(sentence) > 2 and not sentence.endswith("?"):
                result.append((sentence, page["url"]))
    return result


def matches(text, pattern):
    """(position, words) of every hit. A pattern that reads the whole sentence marks its words with (?P<word>...)."""
    group = "word" if "word" in pattern.groupindex else 0
    return [(m.start(group), m[group]) for m in pattern.finditer(text)]


def proof(item, *patterns):
    """Quote, url and the words the rules matched (the app highlights them).
    A long text (e.g. a list of links) is cut around the first match."""
    quote, url = item
    if len(quote) > 300:
        first_hit = next((hits[0][0] for hits in (matches(quote, p) for p in patterns) if hits), 0)
        start = max(0, first_hit - 120)
        quote = ("… " if start else "") + quote[start : start + 280].strip() + " …"
    words = [word for pattern in patterns for _, word in matches(quote, pattern)]
    return {"quote": quote, "url": url, "words": list(dict.fromkeys(words))}


def first(items, *patterns):
    """First sentence that matches all patterns."""
    return next((i for i in items if all(p.search(i[0]) for p in patterns)), None)


def close(items, a, b, distance=1):
    """First sentence with a, where b is at most `distance` sentences away on the same page."""
    for n, (sentence, url) in enumerate(items):
        if a.search(sentence):
            window = [s for s, u in items[max(0, n - distance) : n + distance + 1] if u == url]
            if any(b.search(s) for s in window):
                return items[n]
    return None


def on_dexa_page(pages, items):
    """A sentence about body composition on a page whose title or address is about DEXA.
    "DEXA" itself often stands only in the headline."""
    urls = {
        page["url"] for page in pages if DEXA.search(re.sub(r"[-_/.]", " ", page["url"]) + " " + page.get("title", ""))
    }
    return first([item for item in items if item[1] in urls], BODY_COMPOSITION)


def in_region(pages, postcodes):
    """Does the website name an address in the region? postcodes: a pattern from data/catalog.json."""
    text = clean("\n".join(page["text"] for page in pages))
    return bool(re.search(rf"(?<![\d.,/-])(?:{postcodes}),?\s+[A-ZÄÖÜ][a-zäöüß]+", text))


def dexa(pages):
    items = sentences(pages)
    if not first(items, DEXA):
        return "no", None
    own = [item for item in items if not OTHER_METHOD.search(item[0]) and not ARTICLE_URL.search(item[1])]
    both = (
        first(own, DEXA, BODY_COMPOSITION, OFFER)
        or first(own, DEXA, BODY_COMPOSITION)
        or close(own, DEXA_METHOD, BODY_COMPOSITION, distance=2)
        or on_dexa_page(pages, own)
    )
    blocked = first(items, DEXA_BLOCK)
    if both and not blocked:
        return "yes", proof(both, DEXA, BODY_COMPOSITION)
    sign = (
        blocked
        or both
        or first(items, DEXA, BODY_COMPOSITION)
        or first(items, WHOLE_BODY, DEXA)
        or close(items, WHOLE_BODY, DEXA)
        or close(items, BODY_COMPOSITION, DEXA)
    )
    return ("check", proof(sign, DEXA_BLOCK, BODY_COMPOSITION, WHOLE_BODY, DEXA)) if sign else ("no", None)


def blood(pages):
    items = sentences(pages)
    orders = [i if LAB.search(i[0]) or not OTHER_EXAM.search(i[0]) else ("", i[1]) for i in items]
    order = close(orders, SELF_ORDER, LAB)
    draw = first(items, BLOOD_DRAW, ON_SITE) or close(items, BLOOD_DRAW, ON_SITE)
    blocked = first(items, BLOOD_BLOCK)
    if blocked:
        return "check", proof(blocked, BLOOD_BLOCK)
    if order and draw:
        return "yes", {**proof(order, SELF_ORDER, LAB), "blood_draw": proof(draw, BLOOD_DRAW, ON_SITE)}
    weak = order or close(items, SELF_PAY_WEAK, LAB)
    return ("check", proof(weak, SELF_ORDER, SELF_PAY_WEAK, LAB)) if weak else ("no", None)


def features(pages, service):
    """Features named on the website, each with its proof."""
    if service == "dexa":  # a radiology also writes about other scans: "Den Befund besprechen wir" about a mammography
        pages = [page for page in pages if DEXA.search(clean(page.get("title", "") + "\n" + page["text"]))]
    items = sentences(pages)
    if service == "blood":
        items = [item for item in items if not NOT_BLOOD.search(item[0])]
    found = {}
    for name, pattern in FEATURES[service].items():
        hit = first(items, pattern)
        if hit:
            found[name] = proof(hit, pattern)
    return found
