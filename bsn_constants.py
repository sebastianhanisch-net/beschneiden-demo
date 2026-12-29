"""Stellungen, Regler-Grenzen, Presets und Partie-Einstellungen der Demo „Beschneiden“."""

START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"

# Die Engine bis zum Stück davor (Ruhesuche, Sortierung, Tabelle, Null- und Aspirationsfenster, Null-Zug, späte Züge kürzen, volle Bewertung)
BASIS = "qs,order,tt,pvs,asp,nmp,lmr,eval=full,ttbits=16"

# Die vier Schalter: Einstellungswort des Kerns -> Anzeigename
SCHALTER = {
    "rfp": "weit genug über der Schranke",
    "fut": "Zug bringt nicht genug",
    "lmp": "späte stille Züge auslassen",
    "see": "Abtauschwert in der Ruhesuche",
}
BESCHNEIDEN = ("rfp", "fut", "lmp")

# ---------- Regeln des Rechenkerns (für die Erklärtexte und den zweiten Rechenweg in den Tests) ----------

RFP_TIEFE, RFP_MARGE = 3, 120            # bis Resttiefe 3; Bewertung - 120 je Halbzug >= Schranke
FUT_TIEFE, FUT_GRUND, FUT_JE = 2, 100, 150    # bis Resttiefe 2; Bewertung + 100 + 150 je weiterem Halbzug <= Schranke
LMP_TIEFE = 3                             # bis Resttiefe 3; ab dem (4 + 2 Tiefe²)-ten stillen Zug (es zählen alle stillen Züge)


def lmp_grenze(tiefe: int) -> int:
    """Stille Züge, die höchstens gezählt werden, bevor weitere stille Züge wegfallen."""
    return 3 + 2 * tiefe * tiefe


# Schlüssel -> (Anzeigename, FEN)
STELLUNGEN = {
    "start": ("Startstellung", START),
    "kiwipete": ("Volles Mittelspiel („Kiwipete“)", "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"),
    "tausch": ("Abtausch auf d5", "3r2k1/5ppp/4p3/3n4/8/2N5/5PPP/3R2K1 w - - 0 1"),
    "eroeffnung": ("Abtausch in der Eröffnung", "r2qkb1r/ppp2ppp/2n2n2/3pp1B1/2B1P1b1/3P1N2/PPP2PPP/RN1QK2R w KQkq - 0 1"),
    "mittelspiel": ("Ruhiges Mittelspiel", "r4rk1/1pp1qppp/p1np1n2/2b1p1B1/2B1P1b1/P1NP1N2/1PP1QPPP/R4RK1 w - - 0 10"),
    "endspiel": ("Turmendspiel mit Bauern", "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1"),
    "verfehlt": ("Freier Bauer auf e4", "rnbqkbnr/1pppp1pp/8/p7/4p3/5Q1N/PPPP1PPP/RNB1KB1R w KQkq - 0 1"),
}

# Zwölf feste Stellungen für die Knotenzählung: vier bekannte Teststellungen und acht zufällig erspielte Eröffnungen.
ZWOELF = (
    START,
    STELLUNGEN["kiwipete"][1],
    STELLUNGEN["endspiel"][1],
    STELLUNGEN["mittelspiel"][1],
    "rnb1kbn1/pp1ppppr/1q6/7p/2pNP2P/5P2/PPPP2P1/RNBQKB1R w KQq - 3 1",
    "rnbqkbnr/1pppp3/p4p2/5Ppp/2P5/1P6/P2PP1PP/RNBQKBNR w KQkq - 0 1",
    "rnbqkbn1/ppp1p1pr/3p1p2/1P5p/8/P1P2N2/3PPPPP/RNBQKB1R w KQq - 0 1",
    "rn1qkbnr/pb1pppp1/2p4p/7Q/1pP1P2P/N7/PP1P1PP1/R1B1KBNR w KQkq - 2 1",
    "1rbqkbnr/ppp3pp/2n5/3ppp2/7P/1P4P1/P1PPPP1R/RNBQKBN1 w Qk - 1 1",
    "rnb1kbnr/pppp1pp1/4p2p/8/1P1q4/P2P2PN/2P1PP1P/RNBQKB1R w KQkq - 1 1",
    "r1b1kb1r/pppp1pp1/2n4n/4p1qp/1P3N2/2P3P1/P2PPP1P/RNBQKB1R w KQkq - 1 1",
    "rnbqkbnr/1p3pp1/p1ppp2p/7P/6P1/1PP5/P2PPP2/RNBQKBNR w KQkq - 0 1",
)

# ---------- Regler ----------

TIEFE_MIN, TIEFE_MAX, TIEFE_STANDARD = 3, 6, 5
KNOTEN_TIEFE_MIN, KNOTEN_TIEFE_MAX, KNOTEN_TIEFE_STANDARD = 1, 3, 2     # Resttiefe im Blick in eine Stellung
SCHRANKE_MIN, SCHRANKE_MAX, SCHRANKE_STANDARD = -6.0, 6.0, 0.5         # Bauern über (+) oder unter (-) der Bewertung jetzt
SCHRANKE_SCHRITT = 0.5

# ---------- Messreihen ----------

# Name -> Einstellungswörter zusätzlich zu BASIS
VARIANTEN = (
    ("ohne Beschneiden", ""),
    ("weit genug über der Schranke", "rfp"),
    ("Zug bringt nicht genug", "fut"),
    ("späte stille Züge auslassen", "lmp"),
    ("alle drei Regeln", "prune"),
    ("Abtauschwert", "see"),
    ("alle drei und Abtauschwert", "prune,see"),
)
KOSTEN_TIEFEN = (3, 4, 5, 6, 7)
REGEL_TIEFE = 5
SCHWELLE = 50     # Bewertungspunkte (100 = ein Bauer): ab dieser Differenz gilt ein Zug als schlechter oder besser

# ---------- Partien ----------

VOLL = "qs,order,tt,pvs,asp,nmp,lmr,chk,prune,see,eval=full,ttbits=16"     # alle Suchtechniken der Reihe, Bewertung von Hand
DUELLE = (
    {"name": "Volle Engine: Beschneiden", "a": VOLL, "b": VOLL.replace("prune,", ""), "knoten": 8000},
    {"name": "Volle Engine: weit genug über der Schranke", "a": VOLL, "b": VOLL.replace("prune,", "fut,lmp,"), "knoten": 8000},
    {"name": "Volle Engine: Zug bringt nicht genug", "a": VOLL, "b": VOLL.replace("prune,", "rfp,lmp,"), "knoten": 8000},
    {"name": "Volle Engine: späte stille Züge", "a": VOLL, "b": VOLL.replace("prune,", "rfp,fut,"), "knoten": 8000},
    {"name": "Volle Engine: Abtauschwert", "a": VOLL, "b": VOLL.replace("see,", ""), "knoten": 8000},
    {"name": "Volle Engine: Schachverlängerung", "a": VOLL, "b": VOLL.replace("chk,", ""), "knoten": 8000},
    {"name": "Engine bis zu den späten Zügen: Beschneiden", "a": BASIS + ",prune", "b": BASIS, "knoten": 8000},
    {"name": "Engine bis zu den späten Zügen: Abtauschwert", "a": BASIS + ",see", "b": BASIS, "knoten": 8000},
)

_ALLE = {"tiefe": 5, "rfp": True, "fut": True, "lmp": True, "see": True, "knoten_tiefe": 2}

PRESETS = {
    "Späte stille Züge (Voreinstellung)": {"stellung": "mittelspiel", **_ALLE, "schranke": 0.5},
    "Zug bringt nicht genug": {"stellung": "mittelspiel", **_ALLE, "schranke": 3.0},
    "Weit über der Schranke": {"stellung": "mittelspiel", **_ALLE, "schranke": -3.0},
    "Abtausch auf einem Feld": {"stellung": "tausch", **_ALLE, "schranke": 2.0},
    "Beschneiden verfehlt den Zug": {"stellung": "verfehlt", **_ALLE, "schranke": 1.5},
}
PRESET_HELP = {
    "Späte stille Züge (Voreinstellung)": "31 der 46 Züge werden weggelassen, weil sie zu spät an der Reihe sind. In den Partien der vollen Engine (8.000 Knoten je Zug) schadete diese Regel.",
    "Zug bringt nicht genug": "Die Schranke liegt hoch: 41 stille Züge werden ungesehen weggelassen.",
    "Weit über der Schranke": "Die Bewertung liegt drei Bauern über der Schranke: kein einziger Zug wird gerechnet.",
    "Abtausch auf einem Feld": "Zwei Angreifer je Seite auf d5: Der Springer darf schlagen, der Turm sollte es nicht.",
    "Beschneiden verfehlt den Zug": "Bei Tiefe 5 spielt die beschneidende Suche einen anderen Zug; die volle Suche holt den Bauern auf e4.",
}
