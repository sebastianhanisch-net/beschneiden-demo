# Beschneiden: Züge ungesehen weglassen – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-beschneiden-demo.streamlit.app/)**

Neuntes Stück der Reihe **Schachengine** („Konzepte“) für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Die Reihe baut eine
kleine Engine Stück für Stück auf. Hier kommen drei Regeln zum **Beschneiden** (englisch *pruning*) und der **Abtauschwert** (*static exchange
evaluation*) hinzu.

## Warum dieses Problem

Nahe am **Horizont** (nur noch wenige Halbzüge bis zum Ende der Rechnung; ein Halbzug ist ein Zug einer Seite) rechnet eine Suche viele Züge, die
voraussichtlich nichts bringen. **Kernfrage:** Welche Züge darf man ungesehen weglassen, und was geht dabei verloren? Anders als beim Kürzen später Züge
wird ein weggelassener Zug an dieser Stelle nicht nachgeprüft.

## Modell

Eine Suche fragt tief im Baum, ob eine Stellung der Seite am Zug mehr bringt, als sie anderswo schon sicher hat (die **Schranke**). Jede Stellung hat
eine **Bewertung** ohne Vorausrechnen (in Bauern). Ein **stiller** Zug schlägt nichts und wandelt nicht um.

| Schalter | Resttiefe | Bedingung | Was wegfällt |
|---|---|---|---|
| Weit genug über der Schranke | bis 3 Halbzüge | Bewertung mehr als 1,2 Bauern je Halbzug über der Schranke | alle Züge der Stellung |
| Zug bringt nicht genug | bis 2 Halbzüge | Bewertung mindestens 1,0 (1 Halbzug) bzw. 2,5 (2 Halbzüge) Bauern unter der Schranke | stille Züge ab dem zweiten |
| Späte stille Züge | bis 3 Halbzüge | ab dem 6., 12. bzw. 22. stillen Zug (1, 2, 3 Halbzüge) | stille Züge |
| Abtauschwert | Ruhesuche | der Abtausch auf dem Feld verliert Material | der Schlagzug |

„Zug bringt nicht genug“ und „Späte stille Züge“ lassen Züge, die Schach geben, stehen; „Weit genug über der Schranke“ verwirft die ganze Stellung samt
Schachgeboten, und der Abtauschwert kann auch schlagende Schachgebote auslassen. Im Schach wird nichts weggelassen. Die Schwellen sind eigene, ungestimmte Werte.

## Methodik

- **Rechenkern** `schachkern` 0.3.0 in Rust, derselbe wie in den anderen Stücken. Die Demo vergleicht dieselbe Engine (Ruhesuche, Zugsortierung,
  Transpositionstabelle, Null- und Aspirationsfenster, Null-Zug, Kürzung später Züge, volle Bewertung; die „kleine Engine“) mit und ohne die vier Schalter.
- **Regler:** Stellung, Suchtiefe (3 bis 6 Halbzüge), die vier Schalter; für den „Blick in eine Stellung“ die Resttiefe (1 bis 3) und die Schranke als
  Abstand zur Bewertung dieser Stellung.
- **Zweiter Rechenweg** in Python: die drei Regeln sind in `tests/test_oracle_beschneiden.py` neu geschrieben, der Abtauschwert in
  `tools/abtausch_voll.py` durch vollständiges Aufzählen der Schlagfolgen.

## Befunde (gemessen, keine Behauptungen)

**Von Hand: zwei Angreifer je Seite.** Auf d5 steht ein schwarzer Springer, angegriffen von Sc3 und Td1, gedeckt vom Bauern e6 und vom Turm d8
(Stellung „Abtausch auf d5“). Die Spalten 1 bis 4 sind der Stand nach dem k-ten Schlag aus Sicht der Seite, die gerade geschlagen hat; jede Seite darf
auch aufhören, deshalb ergibt sich der Abtauschwert rückwärts.

| Zug | 1 | 2 | 3 | 4 | Abtauschwert |
|---|---|---|---|---|---|
| Sc3×d5 | +3,2 | 0,0 | +1,0 | +4,0 | 0,0 |
| Td1×d5 | +3,2 | +1,8 | -0,8 | +4,0 | -1,8 |

Mit dem Schalter „Abtauschwert“ rechnet die Ruhesuche Sc3×d5 und lässt Td1×d5 aus.

**Voreinstellung der Demo** (Ruhiges Mittelspiel, Tiefe 5, alle vier Schalter): beide wählen Sc3–d5, mit 3.953 statt 20.988 Knoten. In der ganzen Suche
fallen 250 Stellungen ohne Zug, 2.942 Züge „bringt nicht genug“, 1.129 späte stille Züge und 2.045 Schlagzüge in der Ruhesuche weg.

**Was spart jede Regel?** Angesehene Knoten über zwölf feste Stellungen, mit allen flacheren Tiefen davor:

| Tiefe | ohne | weit über | nicht genug | späte stille | alle drei | Abtauschwert | drei + Abtausch |
|---|---|---|---|---|---|---|---|
| 3 | 25.405 | 19.279 | 24.340 | 16.359 | 12.816 | 11.129 | 6.368 |
| 4 | 58.047 | 44.138 | 50.775 | 31.047 | 27.124 | 30.084 | 14.902 |
| 5 | 192.381 | 143.795 | 172.666 | 146.514 | 85.983 | 77.170 | 42.975 |
| 6 | 367.077 | 263.950 | 295.330 | 267.173 | 174.244 | 189.967 | 90.114 |
| 7 | 721.697 | 514.883 | 570.253 | 568.343 | 387.340 | 429.629 | 226.538 |

Bei Tiefe 5: „Faktor“ ist die Knotenzahl ohne Beschneiden geteilt durch die mit, „Median“ der Median der zwölf Faktoren je Stellung, dazu in wie vielen
Stellungen derselbe Zug gewählt wird wie ohne Beschneiden:

| Schalter | Faktor | Median | gleicher Zug |
|---|---|---|---|
| weit genug über der Schranke | 1,34 | 1,12 | 12 von 12 |
| Zug bringt nicht genug | 1,11 | 1,14 | 12 von 12 |
| späte stille Züge auslassen | 1,31 | 1,17 | 8 von 12 |
| alle drei Regeln | 2,24 | 1,35 | 9 von 12 |
| Abtauschwert | 2,49 | 1,50 | 12 von 12 |
| alle drei und Abtauschwert | 4,48 | 2,09 | 8 von 12 |

**Wie oft ändert sich der Zug?** 200 Stellungen nach je sechs zufälligen, ungefähr ausgeglichenen Eröffnungszügen, Tiefe 5. „Knoten“ ist der Anteil an den
Knoten ohne Beschneiden; „schlechter“ und „besser“ zählen die Stellungen, in denen der andere Zug um mindestens einen halben Bauern schlechter oder
besser bewertet ist. Zur Bewertung wird die Stellung nach dem Zug ohne Beschneiden mit einem Halbzug weniger ausgerechnet; das ist selbst nur eine
Näherung.

| Schalter | Knoten | gleich | schlechter | besser |
|---|---|---|---|---|
| ohne Beschneiden | 100,0 % | 200 | 0 | 0 |
| weit genug über der Schranke | 95,4 % | 194 | 1 | 0 |
| Zug bringt nicht genug | 90,7 % | 200 | 0 | 0 |
| späte stille Züge auslassen | 62,9 % | 102 | 2 | 1 |
| alle drei Regeln | 57,2 % | 101 | 2 | 1 |
| Abtauschwert | 70,6 % | 188 | 0 | 0 |
| alle drei und Abtauschwert | 38,1 % | 99 | 2 | 1 |

Zum Vergleich, dieselben Stellungen und Tiefe: wie oft die Engine denselben Zug wählt, wenn statt dessen eine andere Technik der Reihe fehlt. Die drei
Regeln zusammen ändern den Zug in diesen Stellungen öfter als jede davon:

| ohne diese Technik | gleicher Zug von 200 |
|---|---|
| ohne Transpositionstabelle | 163 |
| ohne Zugsortierung | 144 |
| ohne Null-Zug | 198 |
| ohne späte Züge kürzen | 135 |

**Was bringt jede Regel im Spiel?** Je 200 Eröffnungen mit getauschten Farben (400 Partien), 8.000 Knoten je Zug für beide Seiten. Elo-Unterschied aus
Sicht der Seite mit der Technik, mit 95-%-Bereich. „Volle“: alle Suchtechniken der Reihe mit der Bewertung von Hand (ohne gelernte Gewichte und Netz), auch die Schachverlängerung, gegen dieselbe ohne die genannte; bei einer einzelnen Regel bleiben die anderen beiden an.
„Kleine“: die Engine dieser Demo (ohne Schachverlängerung), mit gegen ohne.

| Engine | Technik | Siege / Remis / Niederlagen | Elo |
|---|---|---|---|
| volle | Beschneiden | 177 / 103 / 120 | +50 (+20 bis +81) |
| volle | weit genug über der Schranke | 203 / 94 / 103 | +89 (+62 bis +117) |
| volle | Zug bringt nicht genug | 173 / 104 / 123 | +44 (+16 bis +72) |
| volle | späte stille Züge | 125 / 107 / 168 | -37 (-66 bis -10) |
| volle | Abtauschwert | 206 / 95 / 99 | +95 (+67 bis +125) |
| volle | Schachverlängerung | 176 / 78 / 146 | +26 (-2 bis +54) |
| kleine | Beschneiden | 146 / 84 / 170 | -21 (-53 bis +11) |
| kleine | Abtauschwert | 210 / 92 / 98 | +100 (+70 bis +132) |

In der vollen Engine bei 8.000 Knoten je Zug: **„weit genug über der Schranke“, „bringt nicht genug“ und der Abtauschwert helfen, das Auslassen später
stiller Züge schadet** (knapp: die Bereiche sind nicht für die mehreren Vergleiche korrigiert; jede Regel zusätzlich zu den übrigen Techniken, mit den Schwellen oben; andere Schwellen wurden nicht gemessen). Alle drei Regeln zusammen bringen in der vollen Engine etwas,
in der kleinen Engine dieser Demo ist kein Nutzen belegt.

**Fußnote Schachverlängerung** (steht die Seite am Zug im Schach, wird die Stellung einen Halbzug tiefer gerechnet): kein nachweisbarer Nutzen (Zeile
oben), dafür mehr Knoten über die zwölf Stellungen. Stockfish führt sie seit Version 16.1 nicht mehr.

| Tiefe | ohne | mit Schachverlängerung | gleicher Zug |
|---|---|---|---|
| 5 | 192.381 | 237.508 | 11 von 12 |
| 6 | 367.077 | 444.297 | 10 von 12 |

**Abtauschwert gegen vollständiges Aufzählen.** In 212 Stellungen (die 200 Eröffnungen und die zwölf festen) gibt es 140 Schlagzüge, 92 davon verlieren
Material; Kern und Aufzählen stimmen in allen überein. In 1.000 Zufallsstellungen (10 bis 50 zufällige Halbzüge, SplitMix64) mit 4.113 Schlagzügen
stimmen sie in 4.112 Fällen überein. Die Ausnahme: Die Dame statt des billigeren Läufers zu nehmen hält eine Linie verschlossen
(`1nb1kNnr/1R2p3/7B/1prp1pb1/8/1P1q2P1/2PpPP1P/2QK1B1R`, Zug Dc1×d2: Kern -4,7, richtig -8,0). Darf jede Seite nur erlaubte Schlagzüge machen
(Fesselungen und Schach beachtet, was der Kern nicht tut), weicht der Wert in 14 Fällen ab (13 wegen Fesselung oder Schach, einer ist die Ausnahme
oben); in einem davon hätte die Ruhesuche den Zug rechnen sollen.

Die Messreihen erzeugt `python tools/messen.py`; `tests/test_claims.py` prüft die Zahlen (teure Reihen an einem Teil, der neu gerechnet wird).

## Ehrliche Grenzen

- **Ungesehen ist ungesehen.** Preset „Beschneiden verfehlt den Zug“: Bei Tiefe 5 holt die Suche ohne Schalter den Bauern auf e4 (Df3×e4, -0,2), mit allen
  Schaltern zieht sie Df3–f4 (-1,0); eine Tiefe weiter findet auch sie Df3×e4.
- **Matt erst später.** In `8/5N2/3P1Q2/8/5N1R/4P3/k7/3K4 w - - 1 1` sieht die Suche ohne Schalter das Matt in 2 ab Tiefe 5, mit „weit genug über der
  Schranke“ erst ab Tiefe 6.
- **Fesselungen** beachtet der Abtauschwert nicht (siehe oben).
- Die Zahlen gelten für diese Engine, diese Schwellen, die genannten Knotenzahlen, Tiefen und Stellungen. Die Partien vergleichen Einstellungen derselben
  Engine; über die Spielstärke gegen Menschen oder andere Programme sagen sie nichts.

## Verifikation

- **Orakel:** Die drei Regeln sind in Python neu geschrieben und stimmen in den geprüften Stellungen, Resttiefen und Schranken Zug für Zug mit dem Protokoll
  des Kerns überein. Alle Schalter aus ergibt dieselbe Knotenzahl wie die Engine des Stücks davor. Der Abtauschwert wird gegen vollständiges Aufzählen
  und von Hand geprüft; gemeldete Matts in den Teststellungen bestätigt ein eigener Mattlöser.
- **Partien:** Die Elo-Werte werden aus den gespeicherten Ergebnissen je Eröffnung neu berechnet; je zwei Eröffnungen je Vergleich spielt der Test neu.
- **Oberfläche:** AppTest für jede Stellung, jedes Preset, jeden Knopf, alle Schalter aus und den Permalink.

## Ausblick

Stockfish beschneidet an mehr Stellen mit feineren Schwellen (Futility am Kindknoten, Weglassen später Züge, Beschneidung nach Abtauschwert, Razoring,
ProbCut). Außerdem verlängert es unter anderem den Zug aus seiner Tabelle, wenn alle anderen deutlich schlechter sind (*singuläre Verlängerung*). Die Demo
baut und misst diese Verlängerung nicht.

## Quellen

- [Stockfish, search.cpp](https://github.com/official-stockfish/Stockfish/blob/bdd7e18ed883af61cb429931b0ee4e4a908ec05c/src/search.cpp):
  die Beschneidungs- und Verlängerungsschritte; [sf_16](https://github.com/official-stockfish/Stockfish/blob/sf_16/src/search.cpp) mit den groben
  Elo-Anmerkungen im Quelltext.
- Schachfiguren: Satz „cburnett“ von Colin M.L. Burnett, der Standard auf Lichess, genutzt unter BSD-Lizenz
  ([figuren/LICENSE.txt](figuren/LICENSE.txt)).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `bsn_algorithm.py` | Anbindung an den Rechenkern, Zugtabelle eines Knotens, Abtauschwert |
| `bsn_constants.py` | Stellungen, Regler, Presets, Schwellen, Partie-Einstellungen |
| `bsn_evaluation.py` | Verdikte, Elo-Rechnung, Messreihen lesen |
| `bsn_presets.py`, `bsn_layout.py`, `bsn_visualization.py` | Permalink und Presets, fester Kopf, Diagramm |
| `schach_brett.py`, `schach_pdf.py`, `schach_wert.py` | Brett, Zugschreibweise, PDF, Werte als Text |
| `tools/messen.py`, `tools/abtausch_voll.py`, `messung/` | Messreihen, vollständiges Aufzählen, Ergebnisse |
| `figuren/` | die zwölf Figuren als SVG, mit Lizenz |
| `modul_frisch.py` | lädt geänderte Hilfsmodule in der Cloud neu |
| `tests/` | Tests, darin `schach_ref.py` als zweiter Rechenweg |

## Bewusst nicht umgesetzt

Die Verlängerungen (außer der Schachverlängerung in der vollen Engine), Razoring, ProbCut, abgestimmte Schwellen und eigene Stellungen als FEN.

## Lokal ausführen

Der Rechenkern kommt unter Linux als fertiges Wheel aus `requirements.txt`. Unter Windows und macOS vorher aus den Quellen des Kerns bauen
(Rust und maturin nötig).

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly und Rust.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
