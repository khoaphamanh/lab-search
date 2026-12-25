"""Offline check of the rules with real sentences from provider websites: python test_rules.py"""

import rules

DEXA = [
    (
        "yes",
        "Im Rahmen der sportmedizinischen Betreuung bieten wir zusätzlich eine DXA-gestützte Körper\u00adzusammensetzungs\u00adanalyse an.",
    ),
    ("yes", "One examination – DEXA body fat measurement €80"),
    (
        "yes",
        "Neben der DEXA zur Beurteilung der Knochendichte bieten wir als Privatleistung (€100) die Messung des Fett-/ Muskelanteils im Körper.",
    ),
    (
        "yes",
        "Die Ganzkörperfettmessung bestimmt das Körperfett. Sie zeigt, wie sich das Gewicht zusammensetzt. Die Untersuchung erfolgt mit der DXA-Methode.",
    ),
    ("check", "Die DXA misst die Knochendichte an der Lendenwirbelsäule. Ganzkörper-Messungen sind ebenfalls möglich."),
    (
        "check",
        "DXA can also determine the body composition. We carry out measurements using DXA ONLY as part of clinical studies.",
    ),
    (
        "check",
        "DXA-Knochendichtemessung und 3D-Bodyscan für eine präzise Körperzusammensetzung — ohne Pauschalwerte.",
    ),
    (
        "check",
        "Die Messung der Ganzkörperzusammensetzung mittels DXA wird bei uns AUSSCHLIEßLICH in Studien durchgeführt. Bitte senden Sie uns daher KEINE Anfragen zu Selbstzahlerleistungen.",
    ),
    (
        "check",
        "Mit der DXA messen wir die Körperzusammensetzung. Für die Untersuchung benötigen wir eine ärztliche Überweisung mit dokumentierter medizinischer Indikation.",
    ),
    ("no", "Die DXA-Messung ist eine nicht-invasive Technik, die verwendet wird, um die Knochendichte zu messen."),
    # Found with Bern, München, Hannover and Salzburg
    (
        "yes",
        "Wir bestimmen die Knochen-, Fett- und Muskelmasse mit Bioimpedanz oder dem wissenschaftlichen Goldstandard: DEXA-Scan. Mehr zur Körperzusammensetzung.",
    ),
    (
        "yes",
        "Zusätzlich wird durch die Detektortechnologie im iDXA™ die Körperzusammensetzung (Muskulatur, Fett) quantitativ erfasst.",
    ),
    ("check", "Unser DEXA-Scan misst die Körperzusammensetzung nicht."),
    (
        "check",
        "Wenn du deine Körperzusammensetzung messen möchtest, empfehlen wir dir einen Anbieter zu suchen welcher eine DEXA Messung anbietet.",
    ),
    (
        "check",
        "DEXA-Körperfettmessung: Da die Körperfettanalyse keinen direkten diagnostischen Zweck erfüllt, kann und darf sie in Deutschland also nicht angeboten werden.",
    ),
    ("no", "Der InBody 580 ist ein Gerät zur bioelektrischen Impedanzanalyse, das die Körperzusammensetzung misst."),
]
BLOOD = [
    ("yes", "Laborleistungen auf Selbstzahlerbasis. Die Blutentnahme findet nach voriger Terminvereinbarung statt."),
    (
        "yes",
        "Für die Auswahl der Laborleistungen benötigen Sie keine ärztliche Überweisung. Buchen Sie einen Termin zur Blutabnahme.",
    ),
    (
        "yes",
        "Kein Arztbesuch, kein Wartezimmer. Fachkundige Blutentnahme venös oder kapillar. Bei Dir zu Hause oder bei uns im Labor.",
    ),
    (
        "yes",
        "Für einen Bluttest bei VampireLab brauchst du keine ärztliche Überweisung. Die Blutentnahme findet in der Praxis statt, am besten mit Termin.",
    ),
    (
        "yes",
        "Wunschlabor Laborpreis + ca. 40 €. Einzelne Laborwerte ohne medizinischen Anlass. Die Blutentnahme findet bei uns statt.",
    ),
    ("check", "Wir passen die Preise für Laborleistungen als IGeL an."),
    (
        "check",
        "Aktuell können keine Termine mehr für Selbstzahler vergeben werden. Termin zur Blutentnahme per E-Mail. Labordiagnostik für Selbstzahler.",
    ),
    (
        "no",
        "Termine in der Selbstzahler-Sprechstunde können Sie online vereinbaren. Blutentnahme/Laborkontrolle in unserer Praxis.",
    ),
    ("no", "Deshalb kann Ihr Arzt Sie direkt zu uns zur Blutabnahme schicken."),
    # Austria and Switzerland
    ("yes", "Ohne Überweisung werden die Laborleistungen privat verrechnet. Blutabnahme bei uns im Labor."),
    ("yes", "Für private Leistungen reicht ein Ausweis. Blutabnahme an allen Standorten, Laboranalysen im Überblick."),
    ("yes", "Laboruntersuchungen ohne ärztliche Verordnung in Zürich. Blutentnahme mit Termin."),
    ("yes", "In unserem Walk-in Labor können Sie Laboranalysen durchführen lassen. Blutentnahme ohne Termin."),
    # Found with Bern, München, Hannover and Salzburg
    ("yes", "Termin für Blutabnahme buchen (entweder BIOGENA Diagnostics® Package oder Laborparameter wählen)"),
    (
        "yes",
        "Test buchen. Wähle Standort und Termin – schnell und einfach direkt online. Bei Aware benötigt unser medizinisches Team in der Regel 2-5 Minuten, um eine Probe zu entnehmen.",
    ),
    ("yes", "Mikronährstoff-Test mit Vollblutanalyse. Preis: 90 Euro. inklusive: Blutabnahme, Organisationsaufwand"),
    (
        "yes",
        "ohne\u00a0Zuweisungsschein: Mit Ihrer Einverständniserklärung werden die gewünschten Untersuchungen durchgeführt. Blutabnahmen von 7 bis 13 Uhr.",
    ),
    (
        "yes",
        "Unsere Laboranalysen und Bluttests sind für Selbstzahler. Du kannst mit, aber auch ohne Voranmeldung bei uns vorbeikommen.",
    ),
    (
        "yes",
        "Ohne Laborauftrag von Ihrer Ärztin sind unsere Leistungen nicht kassenpflichtig. Probenentnahme mit Termin.",
    ),
    (
        "no",
        "MRT-Termin online für Privatversicherte und Selbstzahler. Blutentnahme für das Osteoporose-Labor, in unserer Praxis",
    ),
    (
        "check",
        "Laboranalysen für Selbstzahler. Wellness- oder reine Präventionsuntersuchungen ohne ärztliche Verordnung führen wir nicht durch.",
    ),
    ("check", "Sie benötigen eine Labor-Zuweisung. Blutabnahme ohne Termin, auch für Selbstzahler."),
]


def page(text):
    return [{"url": "test", "title": "", "text": text}]


failed = 0
for name, rule, cases in (("dexa", rules.dexa, DEXA), ("blood", rules.blood, BLOOD)):
    for expected, text in cases:
        answer = rule(page(text))[0]
        if answer != expected:
            failed += 1
            print(f"FAILED {name}: expected {expected}, got {answer}: {text[:90]}")
# The page is about DEXA, the sentence about fat and muscle does not repeat the word. A magazine is not an offer.
for expected, url, text in (
    (
        "yes",
        "https://a.at/leistungen/dexa",
        "DEXA. Full-Body-Composition-Messung: exakte Bestimmung von Körperfett- und Muskelanteil.",
    ),
    ("check", "https://a.at/blog/dexa-scan", "Was ist ein DEXA-Scan? Mit DEXA-Scans Körperfett analysieren."),
):
    answer = rules.dexa([{"url": url, "title": "", "text": text}])[0]
    if answer != expected:
        failed += 1
        print(f"FAILED dexa page: expected {expected}, got {answer}: {url}")
# Addresses: a number before a word is not always a postcode
SALZBURG = r"5[0-4]\d\d"
for expected, text in (
    (True, "Neutorstraße 13, 5020 Salzburg"),
    (True, "Strubergasse 20\n5020\nSalzburg"),
    (False, "1.5020 Patienten, 80331 München"),
    (False, "Telefon 0662 5020 12"),
):
    if rules.in_region(page(text), SALZBURG) != expected:
        failed += 1
        print(f"FAILED in_region: expected {expected}: {text}")
# "Viszeralchirurgie" in a menu is not visceral fat
if "visceral_fat" in rules.features(page("Viszeralchirurgie / Bauchchirurgie"), "dexa"):
    failed += 1
    print("FAILED visceral_fat")
# Real sentences that are not (or only just) a feature
for feature, expected, text in (
    ("prostate", True, "PSA"),
    ("prostate", False, "Ultraschall Sonographie Blase und Prostata Richtwert ca. 60 €"),
    ("thyroid", False, "Schilddrüsensonografie"),
    ("vitamins_minerals", False, "Die Infusion beinhaltet hochdosiertes Vitamin C (7,5 g) und Zink."),
    ("allergy", False, "Ideal bei wiederkehrenden, allergieähnlichen Beschwerden wie Kopfschmerzen."),
    ("no_appointment", True, "Während der Öffnungszeiten sind Blutabnahmen auch ohne Termin möglich."),
    ("no_appointment", False, "Offene Sprechstunde für akut erkrankte Patienten (ohne Termin)"),
    ("price_public", True, "Großer Gesundheitscheck 384 €"),
    ("price_public", False, "Warenkorb 0,00 €*"),
    ("price_public", True, "Kosten: CHF 112.00"),
    ("blood_count", False, "Parameter zur Blutbildung und Sauerstoffversorgung"),
    ("heart_risk", False, "HDL-Cholesterin (High-Density-Lipoprotein)"),
    ("heart_risk", True, "LDL-Cholesterin, Lipoprotein(a), Natrium"),
    ("kidney", False, "Blutabnahme morgens (Nebennierenwerte, Zuckerbelastung)."),
    ("medical_advice", False, "Bitte beachten Sie, dass wir als Labor keine ärztliche Beratung anbieten."),
    ("price_public", True, "€ 85 ,- Privat: € 185,-"),
    ("price_public", False, "Newsletter anmelden & 10€ sichern"),
    ("medical_advice", False, "Preis: 90 Euro, exklusive privatärztlicher Befundbesprechung"),
    ("result_online", False, "labGate-Online-Befund"),
    ("result_online", False, "Hinweis: bitte keine Befunde oder Diagnosen per E-Mail senden."),
    # Found when all quotes in the app were read again
    ("liver", False, "Gpt/l"),
    ("liver", True, "GOT / GPT / gGT"),
    ("blood_sugar", False, "Biovis Blute (Glukose-6-Phosphat-Dehydrogenase, Mitochondriale Aktivität)"),
    ("blood_sugar", False, "DMP – Diabetes, COPD, Asthma, KHK"),
    ("blood_sugar", True, "Glucose (nüchtern)"),
    ("thyroid", False, "Schilddrüsenmedikamente"),
    ("cholesterol", False, "Cholesterin-Senker sind effektiv, können aber zu Nebenwirkungen führen"),
    ("hormones", False, "Parathormon intakt (iPTH)"),
    ("iron", True, "Blutzucker Blutfette Leber und Galle Niere Mineralstoffe Schilddrüse, Eisen, Entzündung Blutbild"),
    ("prostate", False, "Bezahlt wird die Untersuchung nur bei Verdacht auf Prostata-Entzündung."),
    ("allergy", False, "Eosinophile Granulozyten können unter anderem bei Allergien erhöht sein."),
    ("blood_count", True, "Hämatogramm gross (5 Pop.)"),
    ("sti", True, "STI Sexuell übertragbare Infektionen"),
    ("sport_check", True, "Check Sportler"),
    ("no_appointment", True, "Für Ihre Blutabnahme benötigen Sie keinen Termin."),
    ("price_public", True, "Preis: 90 Euro"),
    ("price_public", False, "Weiters senden wir Ihren Befund auch per Post (1,00 € Versandgebühr)."),
    ("result_online", True, "Wir senden Ihnen die Laborresultate bequem per E-Mail zu."),
    ("medical_advice", False, "DNA-Analyse Nutrition (inkl. Testdurchführung & Ergebnisbesprechung)"),
):
    if (feature in rules.features(page(text), "blood")) != expected:
        failed += 1
        print(f"FAILED {feature}: expected {expected}: {text}")
# DEXA features only from pages about DEXA: a radiology also discusses the result of a mammography
for expected, text in (
    (True, "DEXA-Scan. Ein Coach erklärt dir die Resultate am selben Tag."),
    (False, "Mammographie. Den Befund besprechen wir ausführlich mit Ihnen."),
):
    if ("result_explained" in rules.features(page(text), "dexa")) != expected:
        failed += 1
        print(f"FAILED result_explained: expected {expected}: {text}")
# The matched words are part of the quote, also in a long text that is cut and in a rule with a condition before the words
for feature, text, word in (
    ("blood_count", "Werte, " * 60 + "Großes Blutbild, " + "Werte, " * 60, "Blutbild"),
    ("medical_advice", "Nach dem Befund folgt eine Befundbesprechung mit unseren Ärzten.", "Befundbesprechung"),
):
    found = rules.features(page(text), "blood")[feature]
    if found["words"] != [word] or word not in found["quote"]:
        failed += 1
        print(f"FAILED words of {feature}: {found}")
print("all rules ok" if not failed else f"{failed} failed")
raise SystemExit(bool(failed))
