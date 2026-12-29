"""Beschneiden: welche Züge darf man ungesehen weglassen? - interaktive Konzepte-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Dieselbe Schachsuche mit und ohne drei Regeln, die nahe am Horizont Züge gar nicht erst rechnen, und mit dem Abtauschwert in der Ruhesuche:
welcher Zug fällt warum weg, was das an Knoten spart, ob sich der gewählte Zug ändert und was es im Spiel bringt. Rechenkern: `schachkern` (Rust).

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import bsn_algorithm as A
import bsn_constants as C
import bsn_evaluation as E
from bsn_layout import dunkles_design, kopf_css
from bsn_presets import bounds, init_session_state_defaults, load_permalink_settings, sidebar_presets, sync_query_params
from bsn_visualization import knoten_je_tiefe
from schach_brett import am_zug, brett, lies_fen, notation, variante_text
from schach_pdf import bericht
from schach_wert import wert_text, zahl

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Beschneiden – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner="Suche …", max_entries=300)
def _suche(start_fen, modus, tiefe, zuege):
    return A.suche(start_fen, modus, tiefe, 0, zuege)


@st.cache_data(show_spinner="Protokoll der Stellung …", max_entries=300)
def _knoten(fen, modus, resttiefe, abstand):
    return A.knoten_protokoll(fen, modus, resttiefe, abstand)


@st.cache_data(show_spinner=False, max_entries=300)
def _abtausch(fen):
    return A.abtausch_tabelle(fen)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in bsn_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🌿 Züge ungesehen weglassen")
st.markdown(
    """
Eine Schachsuche rechnet in jeder Stellung Zug für Zug nach. Nahe am **Horizont** (nur noch wenige Halbzüge bis zum Ende der Rechnung, ein Halbzug
ist ein Zug einer Seite) kann es lohnen, aussichtslose Züge **gar nicht erst zu rechnen** (Fachwort: *Beschneiden*, englisch *pruning*). Anders als
beim Kürzen wird ein weggelassener Zug an dieser Stelle nicht nachgeprüft. **Welche Züge darf man so weglassen, und was geht dabei verloren?** Weiter unten: zwei Experimente,
**🚧 Wann das schiefgeht** und die **📐 Mathematische Formulierung**.
"""
)

with st.expander("So funktioniert das Beschneiden", expanded=True):
    st.markdown(
        """
Eine Suche fragt tief im Baum meist nur noch: **Bringt diese Stellung der Seite am Zug mehr, als sie anderswo schon sicher hat?** Diesen Wert nennt
die Demo die **Schranke**. Bringt ein Zug mehr, lässt der Gegner die Stellung gar nicht erst zu, und die Suche hört hier auf. Jede Stellung hat
außerdem eine **Bewertung**: eine Schätzung ohne Vorausrechnen (Material und Stellungsmerkmale, in Bauern).

| Regel | Gilt bis | Idee | Was wegfällt |
|---|---|---|---|
| **Weit genug über der Schranke** | 3 Halbzügen Resttiefe | Die Bewertung liegt schon mehr als 1,2 Bauern je Halbzug über der Schranke. | alle Züge der Stellung |
| **Zug bringt nicht genug** | 2 Halbzügen | Die Bewertung liegt mindestens 1 Bauern (1 Halbzug) bzw. 2,5 Bauern (2 Halbzüge) unter der Schranke. | stille Züge außer dem ersten |
| **Späte stille Züge** | 3 Halbzügen | Die Züge sind sortiert; die Regel setzt darauf, dass die hinteren nicht die guten sind. | ab dem 6., 12. bzw. 22. stillen Zug (1, 2, 3 Halbzüge) |

Ein **stiller** Zug schlägt nichts und wandelt nicht um. „Zug bringt nicht genug“ und „Späte stille Züge“ lassen Züge, die Schach geben, stehen;
„Weit genug über der Schranke“ verwirft die ganze Stellung samt Schachgeboten. Im Schach wird nichts weggelassen.

Der vierte Schalter, der **Abtauschwert**, rechnet für einen Schlagzug nur das Schlagen und Zurückschlagen auf diesem Feld durch. Verliert das
Material, rechnet die **Ruhesuche** (die am Ende jeder Variante weiter schlägt, bis die Stellung ruhig ist) den Zug nicht mit, auch wenn er
Schach gibt (außer die Seite am Zug steht selbst im Schach).
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Stellung, Tiefe und Schalter wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    stellung = st.selectbox("Stellung", list(C.STELLUNGEN), format_func=lambda k: C.STELLUNGEN[k][0], key="stellung_select")
    tiefe = st.slider("Suchtiefe (Halbzüge)", *bounds("tiefe_slider"), key="tiefe_slider",
                      help="So viele Züge hintereinander rechnet die Suche voraus, für den Vergleich oben.")
    st.markdown("**Weglassen**")
    rfp = st.toggle("Weit über der Schranke", key="rfp_toggle", help="Ganze Stellung ohne einen Zug abhaken (englisch: reverse futility pruning).")
    fut = st.toggle("Zug bringt nicht genug", key="fut_toggle", help="Stille Züge weglassen, die die Schranke voraussichtlich nicht erreichen (futility pruning).")
    lmp = st.toggle("Späte stille Züge", key="lmp_toggle", help="Stille Züge weit hinten in der Sortierung weglassen (late move pruning).")
    see = st.toggle("Abtauschwert (Ruhesuche)", key="see_toggle", help="Schlagzüge, die beim Abtausch Material verlieren, in der Ruhesuche auslassen (static exchange evaluation).")
    st.markdown("**Blick in eine Stellung**")
    rest = st.slider("Resttiefe (Halbzüge)", *bounds("knoten_tiefe_slider"), key="knoten_tiefe_slider",
                     help="So viele Halbzüge wären von dieser Stellung aus noch zu rechnen. Die Regeln greifen nur bei wenigen.")
    abstand = st.slider("Schranke gegenüber der Bewertung (Bauern)", *bounds("schranke_slider"), step=C.SCHRANKE_SCHRITT, key="schranke_slider",
                        help="Wie viel die Seite am Zug schon sicher hat, gemessen an der Bewertung dieser Stellung: plus heißt, die Stellung müsste "
                             "mehr bringen, als sie jetzt aussieht.")

sync_query_params({"stellung_select": stellung, "tiefe_slider": int(tiefe), "rfp_toggle": bool(rfp), "fut_toggle": bool(fut),
                   "lmp_toggle": bool(lmp), "see_toggle": bool(see), "knoten_tiefe_slider": int(rest), "schranke_slider": float(abstand)})
tiefe, rest, abstand = int(tiefe), int(rest), float(abstand)

if st.session_state.get("bsn_fuer") != stellung:
    st.session_state["bsn_fuer"] = stellung
    st.session_state["bsn_zuege"] = []
zuege = tuple(st.session_state.setdefault("bsn_zuege", []))

stand = A.stand(stellung, zuege)
fen = stand["fen"]
legal = stand["legal"]
ende = stand["ende"]
schalter = sum((bool(rfp), bool(fut), bool(lmp), bool(see)))
MODI = {False: A.einstellung(), True: A.einstellung(rfp, fut, lmp, see)}
ergebnisse = None if ende else {k: _suche(C.STELLUNGEN[stellung][1], MODI[k], tiefe, zuege) for k in (False, True)}
TITEL = {False: "Ohne Schalter", True: "Mit Schaltern"}


def _ziehen(zug):
    st.session_state["bsn_zuege"] = [*st.session_state["bsn_zuege"], zug]


def _zurueck(alle):
    st.session_state["bsn_zuege"] = [] if alle else st.session_state["bsn_zuege"][:-1]


# --- Brett ---------------------------------------------------------------------------------------------------------------------------------

st.markdown("## ♞ Brett")
links, rechts = st.columns([3, 2])
with links:
    zeigt = st.radio("Brett zeigt die Engine", (True, False), format_func=lambda k: TITEL[k].lower(), horizontal=True, key="bsn_zeigt",
                     help="Bestimmt, wessen erwartete Zugfolge die Pfeile zeigen und wessen Zug „Engine zieht“ ausführt.")
    variante = ergebnisse[zeigt]["variante"] if ergebnisse else []
    st.plotly_chart(brett(fen, letzter=zuege[-1] if zuege else None, pfeile=tuple(variante[:4])), width="stretch", key="bsn_brett",
                    config={"displayModeBar": False})
    st.caption(f"Pfeile: die ersten Züge der Zugfolge, die die Engine **{TITEL[zeigt].lower()}** für beide Seiten erwartet.")
with rechts:
    st.markdown(f"**Am Zug:** {am_zug(fen)}" + (" · **Schach!**" if stand["schach"] else ""))
    if ende:
        st.info({
            "matt": "**Schachmatt.**",
            "patt": "**Patt** – remis.",
            "50": "**50-Züge-Regel** – remis.",
            "dreifach": "**Dreimal dieselbe Stellung** – remis.",
            "material": "**Zu wenig Material** – remis.",
        }[ende])
    else:
        zug = ergebnisse[zeigt]["zug"]
        st.markdown(f"**Die Engine würde spielen:** {notation(fen, zug)}")
        st.button("Engine zieht diesen Zug", on_click=_ziehen, args=(zug,), width="stretch", key="bsn_engine", type="primary")
        eigener = st.selectbox("Oder selbst ziehen", sorted(legal), format_func=lambda z: notation(fen, z), key=f"bsn_zugwahl_{stellung}_{len(zuege)}")
        st.button("Ziehen", on_click=_ziehen, args=(eigener,), width="stretch", key="bsn_ziehen")
    b1, b2 = st.columns(2)
    b1.button("Zug zurück", on_click=_zurueck, args=(False,), disabled=not zuege, width="stretch", key="bsn_zurueck")
    b2.button("Von vorn", on_click=_zurueck, args=(True,), disabled=not zuege, width="stretch", key="bsn_vorn")
    if zuege:
        st.caption("Gespielt: " + " · ".join(variante_text(C.STELLUNGEN[stellung][1], list(zuege))))

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown(f"## 🎯 Ohne und mit Schaltern bei Tiefe {tiefe}")
if ende:
    st.info("Die Partie ist zu Ende; „Zug zurück“ oder „Von vorn“ setzt die Suche fort.")
else:
    for spalte, k in zip(st.columns(2), (False, True)):
        with spalte:
            e = ergebnisse[k]
            st.markdown(f"**{TITEL[k]}**")
            st.metric("Bester Zug", notation(fen, e["zug"]))
            st.metric("Erwarteter Wert", wert_text(e["wert"]))
            st.metric("Angesehene Knoten", zahl(e["knoten"]))
    st.caption("Wert in Bauern, aus Sicht der Seite am Zug. Ein Knoten ist eine angesehene Stellung. Findet die Suche ein Matt, hört sie auf, "
               "sobald sie es sicher hat.")
    s = ergebnisse[True]["statistik"]
    st.markdown(f"**Weggelassen in der ganzen Suche:** {zahl(s['rfp'])} Stellungen ohne Zug, {zahl(s['fut'])} Züge „bringt nicht genug“, "
                f"{zahl(s['lmp'])} späte stille Züge, {zahl(s['see_weg'])} Schlagzüge in der Ruhesuche.")

# --- Blick in eine Stellung ----------------------------------------------------------------------------------------------------------------

st.markdown("## 🔍 Blick in eine Stellung: welche Züge fallen weg?")
if ende:
    st.info("Am Ende einer Partie gibt es keine Züge zu prüfen.")
else:
    prot = _knoten(fen, MODI[True], rest, abstand)
    reihen = A.zugzeilen(prot)
    st.markdown(f"Die Demo rechnet diese Stellung so, als läge sie **tief im Baum**: noch {rest} {'Halbzug' if rest == 1 else 'Halbzüge'} Resttiefe, und "
                "die Seite am Zug hat anderswo schon die Schranke sicher.")
    w1, w2 = st.columns(2)
    w1.metric("Bewertung jetzt", E.bauern(prot["bewertung"]))
    w2.metric("Schranke", E.bauern(prot["alpha"]), help="So viel hat die Seite am Zug schon sicher; gefragt ist nur, ob ein Zug mehr bringt.")
    anzahl = A.zaehle(reihen)
    art, text = E.verdikt_knoten(prot["abbruch"], anzahl, len(legal), prot["schach"], schalter)
    getattr(st, art)(text)

    gibt_schach = {z["zug"]: A.stand_nach(fen, z["zug"])["schach"] for z in reihen}

    def _art_zelle(z):
        if z["still"]:
            return "still, Schach" if gibt_schach[z["zug"]] else "still"
        return "Schlag/Umw."

    def _wert_zelle(z):
        return "–" if z["wert"] is None else E.schranke_text(z["wert"], prot["alpha"], prot["alpha"] + 1)

    if reihen:
        st.dataframe(
            [{"Nr.": z["nr"], "Zug": notation(fen, z["zug"]), "Art": _art_zelle(z), "Ergebnis": A.STATUS_TEXT[z["status"]],
              "Wert": _wert_zelle(z), "Knoten": zahl(z["knoten"])} for z in reihen],
            hide_index=True, width="stretch",
        )
        st.caption("Züge in der Reihenfolge der Sortierung. „weg: zu wenig“ und „weg: zu spät“: ungesehen weggelassen. „nicht nötig“: ein früherer Zug "
                   "hat die Schranke schon überschritten. „Wert“: was die Rechnung des Zugs ergab; „≤“ heißt höchstens, „≥“ mindestens.")

# --- Abtauschwert ----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ⚔️ Abtauschwert: lohnt sich das Schlagen?")
if ende:
    st.info("Am Ende einer Partie gibt es nichts zu schlagen.")
else:
    tabelle = _abtausch(fen)
    im_schach = stand["schach"]
    art, text = E.verdikt_abtausch([t["wert"] for t in tabelle], bool(see), im_schach)
    getattr(st, art)(text)
    if tabelle:
        st.dataframe(
            [{"Schlagzug": notation(fen, t["zug"]), "Abtauschwert": E.bauern(t["wert"]),
              "Ruhesuche": "weg" if see and A.in_ruhesuche_weg(t["wert"], im_schach) else "rechnet"} for t in tabelle],
            hide_index=True, width="stretch",
        )
        st.caption("„Abtauschwert“: Material für die Seite am Zug, wenn beide auf dem Feld weiterschlagen dürfen oder aufhören (mit der billigsten "
                   "Figur zuerst; eine Umwandlung zählt nicht mit). „weg“: In der Ruhesuche dieser Engine wird der Zug nicht mitgerechnet. Fesselungen "
                   "beachtet die Rechnung nicht.")
        figuren = lies_fen(fen)
        wahl = st.selectbox("Schlagfolge ansehen", [t["zug"] for t in tabelle], format_func=lambda z: notation(fen, z),
                            key=f"bsn_tauschwahl_{stellung}_{len(zuege)}")
        folge = next(t for t in tabelle if t["zug"] == wahl)["folge"]
        NAMEN = {"p": "Bauer", "n": "Springer", "b": "Läufer", "r": "Turm", "q": "Dame", "k": "König"}
        st.dataframe(
            [{"Schritt": nr, "Schläger": f"{NAMEN[f.lower()]} ({'Weiß' if f.isupper() else 'Schwarz'})", "von": feld, "Bilanz": E.bauern(bilanz)}
             for nr, (feld, f, bilanz) in enumerate(folge, start=1)],
            hide_index=True, width="stretch",
        )
        st.caption(f"Alle Schläge auf {wahl[2:4]}. „Bilanz“: der Stand aus Sicht der Seite, die gerade geschlagen hat, falls danach niemand mehr "
                   "schlägt. Weil jede Seite auch aufhören darf, zählt am Ende nicht die letzte Zeile, sondern der Abtauschwert in der Tabelle oben.")

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Ging hier etwas verloren?")
if ende:
    st.info("Am Ende einer Partie gibt es nichts zu wählen.")
else:
    o, m = ergebnisse[False], ergebnisse[True]
    art, text = E.verdikt(notation(fen, o["zug"]), o["wert"], notation(fen, m["zug"]), m["wert"], o["knoten"], m["knoten"], tiefe, schalter,
                          C.SCHWELLE)
    getattr(st, art)(text)

    zeilen = [f"Stellung: {C.STELLUNGEN[stellung][0]}", f"FEN: {fen}", f"Tiefe: {tiefe}",
              "Schalter: " + (", ".join(name for k, name in C.SCHALTER.items() if {"rfp": rfp, "fut": fut, "lmp": lmp, "see": see}[k]) or "keiner")]
    for k in (False, True):
        e = ergebnisse[k]
        zeilen.append(f"{TITEL[k]}: {notation(fen, e['zug'])}, Wert {wert_text(e['wert'])}, {zahl(e['knoten'])} Knoten, "
                      f"Zugfolge {' '.join(variante_text(fen, e['variante']))}")
    zeilen.append(f"Blick in die Stellung: Resttiefe {rest}, Bewertung {E.bauern(prot['bewertung'])}, Schranke {E.bauern(prot['alpha'])}")
    st.download_button(
        "📄 Vergleich als PDF",
        data=lambda: bericht("Beschneiden", fen, zeilen, ["Nr.", "Zug", "Art", "Ergebnis", "Wert", "Knoten"],
                             [[str(z["nr"]), notation(fen, z["zug"]), _art_zelle(z), A.STATUS_TEXT[z["status"]], _wert_zelle(z), zahl(z["knoten"])]
                              for z in reihen]),
        file_name="beschneiden.pdf", mime="application/pdf", key="bsn_pdf",
    )

st.markdown("---")

# --- Experimente ---------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment: Was spart jede Regel, und wie oft ändert sich der Zug?")
kosten = E.lade("kosten.json")
zeile5 = next(z for z in kosten if z["tiefe"] == C.REGEL_TIEFE)
ohne5 = E.kosten_variante(zeile5, "ohne Beschneiden")["knoten"]
st.caption(f"{zeile5['stellungen']} feste Stellungen, Tiefe {C.REGEL_TIEFE}, Knoten zusammengezählt (mit allen flacheren Tiefen davor); vorab "
           "gerechnet (tools/messen.py).")
st.dataframe(
    [{"Schalter": v["name"], "Knoten": zahl(v["knoten"]), "Anteil": E.anteil(v["knoten"], ohne5),
      "Gleicher Zug": f"{v['gleich']} von {zeile5['stellungen']}"} for v in zeile5["varianten"]],
    hide_index=True, width="stretch",
)
st.caption("„Anteil“: an den Knoten ohne Beschneiden. „Gleicher Zug“: Stellungen mit demselben Zug wie ohne.")
art, text = E.verdikt_kosten(kosten, C.REGEL_TIEFE)
getattr(st, art)(text)
st.plotly_chart(knoten_je_tiefe(kosten), width="stretch", key="bsn_kosten", config={"displayModeBar": False})

regeln = E.regel_zusammen(E.lade("regeln.json"), C.SCHWELLE)
st.markdown(f"**Mehr Stellungen:** {regeln[0]['stellungen']} Eröffnungsstellungen, Tiefe {regeln[0]['tiefe']}")
st.dataframe(
    [{"Schalter": z["name"], "Knoten": E.anteil(z["knoten"], regeln[0]["knoten"]), "Gleich": z["gleich"], "Schlechter": z["schlechter"],
      "Besser": z["besser"]} for z in regeln],
    hide_index=True, width="stretch",
)
st.caption("„Knoten“: Anteil an den Knoten ohne Beschneiden. „Gleich“: Stellungen mit demselben Zug. „Schlechter“ und „Besser“: Stellungen, in denen "
           "der andere Zug um mindestens einen halben Bauern schlechter oder besser bewertet ist. Die Bewertung rechnet die Stellung nach dem Zug ohne "
           "Beschneiden mit einem Halbzug weniger aus, sie ist also selbst nur eine Näherung.")
art, text = E.verdikt_regeln(regeln)
getattr(st, art)(text)

st.subheader("🔬 Experiment: Was bringt jede Regel im Spiel?")
duelle = E.lade("partien.json")
st.caption("Je 200 Eröffnungen mit getauschten Farben (400 Partien), 8.000 Knoten je Zug für beide Seiten; vorab gerechnet (tools/messen.py). "
           "Die Seite mit der Technik gegen dieselbe Engine ohne sie; bei einer einzelnen Regel bleiben die anderen beiden an.")
bilanzen, tabelle_partien, fussnote = [], [], None
for d in duelle:
    engine, technik = d["name"].split(": ")
    b = E.bilanz(d["paare"])
    if technik != "Schachverlängerung":
        bilanzen.append((f"{technik} ({'volle Engine' if engine == 'Volle Engine' else 'kleine Engine'})", b))
        tabelle_partien.append({"Technik": technik, "Engine": "volle" if engine == "Volle Engine" else "kleine",
                                "Elo": f"{b['elo']:+.0f}", "95-%-Bereich": f"{b['von']:+.0f} bis {b['bis']:+.0f}",
                                "S / R / N": f"{b['siege']} / {b['remis']} / {b['niederlagen']}"})
    else:
        fussnote = b
st.dataframe(tabelle_partien, hide_index=True, width="stretch")
st.caption("„Volle“: alle Suchtechniken der Reihe mit der Bewertung von Hand (ohne gelernte Gewichte und Netz), auch die Schachverlängerung. "
           "„Kleine“: die Engine bis zu den späten Zügen, ohne Schachverlängerung, ohne Beschneiden und ohne Abtauschwert. S / R / N: Siege, Remis, Niederlagen der Seite mit der Technik. Elo-Unterschiede zwischen zwei "
           "Einstellungen derselben Engine bei dieser Knotenzahl, keine Angabe zur Spielstärke gegen Menschen oder andere Programme.")
art, text = E.verdikt_partien(bilanzen)
getattr(st, art)(text)
if fussnote:
    st.caption(E.fussnote_schach(fussnote, E.lade("schach.json")))

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wann das schiefgeht")
tausch = E.lade("abtausch.json")
zufall = tausch["zufall"]
reihenfolge = {(f, z) for f, z, *_ in zufall["abweichungen"]}      # Fälle, die schon das vollständige Aufzählen anders sieht
durch_regeln = sum((f, z) not in reihenfolge for f, z, *_ in zufall["erlaubt_abweichungen"])
je_duell = {d["name"]: E.bilanz(d["paare"]) for d in duelle}


def _elo(name):
    b = je_duell[name]
    return f"{b['elo']:+.0f} Elo ({b['von']:+.0f} bis {b['bis']:+.0f})"


st.markdown(
    f"""
| Grenze | Was passiert | Beispiel oder Abhilfe |
|---|---|---|
| **Späte stille Züge auslassen** | Mit dieser Regel zusätzlich zu den beiden anderen war die volle Engine in den Partien bei 8.000 Knoten je Zug schwächer als ohne sie (knapp) | {_elo('Volle Engine: späte stille Züge')}, 400 Partien |
| **Nutzen hängt an der Engine** | Alle drei Regeln: in der vollen Engine nachweisbar besser, in der kleinen Engine dieser Demo nicht | volle {_elo('Volle Engine: Beschneiden')}, kleine {_elo('Engine bis zu den späten Zügen: Beschneiden')} |
| **Ungesehen ist ungesehen** | Ein weggelassener Zug wird an dieser Stelle nicht nachgeprüft, anders als beim Kürzen | Preset „Beschneiden verfehlt den Zug“: bei Tiefe 5 ein anderer, schlechter bewerteter Zug |
| **Stille Züge mit Wirkung** | Drohungen, die erst später wirken, können „zu wenig“ oder „zu spät“ aussehen. Fallen stille Züge tiefer im Baum weg, kann auch die Bewertung eines Schlagzugs kippen (so im Preset, dort zusammen mit dem Abtauschwert) | tiefer suchen; bei Tiefe 6 findet die Suche im Preset den Zug wieder |
| **Matt erst später** | Die Regel „weit genug über der Schranke“ kann ein Matt um eine Tiefe verschieben | `8/5N2/3P1Q2/8/5N1R/4P3/k7/3K4 w - - 1 1`: ohne Schalter Matt ab Tiefe 5, mit dieser Regel ab Tiefe 6 |
| **Fesselungen** | Der Abtauschwert beachtet sie nicht | In {zahl(zufall['schlagzuege'])} Schlagzügen aus {zahl(zufall['stellungen'])} Zufallsstellungen weicht er in {zufall['erlaubt_anders']} Fällen von der Rechnung mit erlaubten Zügen ab ({durch_regeln} durch Fesselung oder Schach), {zufall['weg_obwohl_gut']}-mal mit falschem „weg“ |
| **Billigste Figur zuerst** | Manchmal ist eine teurere Figur die bessere Wahl (sie hält eine Linie verschlossen) | {len(zufall['abweichungen'])} von {zahl(zufall['schlagzuege'])} Schlagzügen weichen vom vollständigen Aufzählen ab |
| **Ungestimmte Schwellen** | Die Grenzen (1,2 Bauern, 1 und 2,5 Bauern, 6./12./22. Zug) sind eigene Werte, nicht abgestimmt | andere Werte wurden nicht gemessen |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Lesehilfe.** Gegeben ist ein Knoten (eine Stellung) tief im Baum mit Resttiefe $d$ Halbzügen und der Frage, ob die Seite am Zug mehr als $\alpha$
erreicht. Gesucht ist, welche Züge dafür gar nicht gerechnet werden.

| Symbol | Bedeutung |
|---|---|
| $\alpha$ | Schranke: was die Seite am Zug schon sicher hat; die Suche fragt nur „mehr als $\alpha$?“ |
| $\beta$ | ab hier lässt der Gegner die Stellung nicht zu; in Knoten mit Nullfenster ist $\beta = \alpha + 0{,}01$ (die Regeln greifen auch bei weiterem Fenster) |
| $e$ | Bewertung der Stellung ohne Vorausrechnen, in Bauern |
| $d$ | Resttiefe in Halbzügen |
| $q_i$ | Zahl der stillen Züge bis einschließlich Zug $i$ in der Sortierung |

**Weit genug über der Schranke** (ganze Stellung, nicht im Schach, nicht an der Wurzel):
$$d \le 3 \;\text{und}\; e - 1{,}2\,d \ge \beta \;\Rightarrow\; \text{Antwort } e, \text{ ohne einen Zug.}$$

**Je Zug** $i \ge 2$ (stiller Zug ohne Schachgebot, Seite am Zug nicht im Schach, nicht an der Wurzel, mindestens ein bisher gerechneter Zug führt nicht ins Matt):
$$\text{weg, falls } \big(d \le 2 \text{ und } e + 1{,}0 + 1{,}5\,(d-1) \le \alpha\big) \;\text{oder}\; \big(d \le 3 \text{ und } q_i > 3 + 2d^2\big).$$

Daraus folgen die Zahlen oben: bei $d = 1, 2, 3$ fällt ab dem 6., 12. bzw. 22. stillen Zug alles Stille weg, soweit die Voraussetzungen oben gelten.

**Abtauschwert.** $g_0$ ist der Wert der geschlagenen Figur, $g_k = v_{k-1} - g_{k-1}$ der Stand nach dem $k$-ten Schlag aus Sicht der Seite, die
schlug ($v_{k-1}$ der Wert der Figur, die gerade auf dem Feld stand). Weil jede Seite auch aufhören darf, wird rückwärts gerechnet:
$$g_{k-1} \leftarrow \min\big(g_{k-1},\, -g_k\big) \quad (k = n-1, \dots, 1), \qquad \text{Ergebnis } g_0.$$
Werte der Figuren: Bauer 1, Springer 3,2, Läufer 3,3, Turm 5, Dame 9. Die Ruhesuche lässt Schlagzüge mit $g_0 < 0$ aus, außer im Schach.

**Stockfish** ([search.cpp](https://github.com/official-stockfish/Stockfish/blob/bdd7e18ed883af61cb429931b0ee4e4a908ec05c/src/search.cpp))
beschneidet an mehr Stellen und mit feineren Schwellen: Futility am Kindknoten bis Tiefe 18 mit wachsender Marge, ein Weglassen später stiller Züge ab
Zugzahl $(3 + \text{Tiefe}^2) / (2 - \text{improving})$, eine Beschneidung nach Abtauschwert mit wachsenden Schwellen, dazu Razoring und ProbCut. Die
Anmerkungen im Quelltext von Stockfish 16 nennen dafür grobe Elo-Zahlen (Futility rund 40, spätes Weglassen rund 8, Abtauschwert rund 11); sie sind
alt, gelten für das Entfernen aus dem ganzen Stockfish und lassen sich nicht auf diese kleine Engine übertragen.

**Ausblick: tiefer statt weg.** Eine Suche kann einzelne Züge auch **verlängern**. In Stockfish gilt das unter anderem für den Zug aus seiner Tabelle,
wenn alle anderen deutlich schlechter sind (*singuläre Verlängerung*): ab Tiefe 6 (auf ehemaligen Hauptvarianten-Knoten 7) wird ohne diesen Zug mit
halber Tiefe und gesenkter Schranke gesucht; scheitern alle anderen deutlich, wird er um 1 bis 3 Halbzüge verlängert. Die Anmerkungen in Stockfish 16
nennen für alle Verlängerungen zusammen rund 100 Elo, davon rund 94 für die singuläre (Stockfish 17: rund 76). Diese Demo baut sie nicht und hat sie
nicht gemessen.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
