# HR Analytics: Deutschland

Ein HR-Dashboard im Power-BI-Stil für ein deutsches Industrieunternehmen,
aufgebaut auf der MySQL-Beispieldatenbank "employees". Interaktive
Web-Version (Chart.js) plus ein Power-BI-Paket (Sternschema, DAX,
Layout-Spezifikation).

**Live-Dashboard:** https://rashedrana.github.io/dashboards/hr-analytics/
**Datenmodell-Seite:** https://rashedrana.github.io/dashboards/hr-analytics/model.html

## Datensatz: bitte zuerst lesen

Quelle: **MySQL-Beispieldatenbank "employees"** (`datacharmer/test_db`
auf GitHub: https://github.com/datacharmer/test_db), auch in der
offiziellen MySQL-Dokumentation verlinkt. Die Daten wurden ursprünglich
von Fusheng Wang und Carlo Zaniolo bei **Siemens Corporate Research**
für Datenbanktests erstellt; Giuseppe Maxia baute das relationale
Schema, Patrick Crews exportierte es in relationale Form.

**Dies sind veröffentlichte BEISPIELDATEN, keine echten
Mitarbeiterdaten eines realen Unternehmens.** Mitarbeiter, Gehälter,
Titel und Abteilungsverläufe sind generierte Testdaten. Das Dashboard
ist das HR-Cockpit eines deutschen Industrieunternehmens auf diesen
Daten, so wie HR-Reporting in einem deutschen Unternehmen aussieht
(Personalbestand, Betriebszugehörigkeit, Gehaltsbänder,
Abteilungsmix, Frauenanteil), aber keine Zahl hier ist die Angabe
eines echten Mitarbeiters. Dem Datensatz liegt keine Lizenzdatei bei;
er wird hier als veröffentlichte MySQL-Beispieldatenbank mit
Quellenangabe verwendet.

## Geprüfte Zeilenzahlen

Aus den Dump-Dateien gezählt (`test_db-master/load_*.dump`, nur lokal,
nie eingecheckt). Zeilen sind Datentupel, keine Rohzeilen: siehe
`prep.py` und den Hinweis zu den Gehaltsdateien im englischen README.

| Tabelle | Zeilen | Granularität |
|---|---|---|
| employees | 300.024 | eine Zeile pro Mitarbeiter |
| departments | 9 | eine Zeile pro Abteilung |
| dept_emp | 331.603 | eine Zeile pro Mitarbeiter-Abteilung-Zuordnung |
| dept_manager | 24 | eine Zeile pro Manager-Zuordnung |
| titles | 443.308 | eine Zeile pro Mitarbeiter-Titel-Zeitraum |
| salaries | 2.844.047 | eine Zeile pro Mitarbeiter-Gehalt-Zeitraum |
| **Gesamt** | **3.919.015** | |

## Kennzahlen

240.124 aktuelle Mitarbeiter, 59.900 Abgänge, Höchststand 266.209 im
Jahr 1997, größte Abteilung Development (61.386), 40,0 % Frauen,
Durchschnittsgehalt der in einem Jahr beginnenden Gehaltszeiträume
53.182 (1985) bis 72.684 (2002), geschlechtsspezifische Gehaltslücke
0,1 % bei den aktuellen Gehältern. Stichtag 1. Januar 2002. Die
Gehaltsangaben stehen in den Einheiten des Datensatzes.

## Umfang und Projektstruktur

21 Geschäftsfragen, jede mit eigenem Visualisierungstyp, mit einer
Statistikzeile unter jedem Panel und einem sichtbaren
Datenquellen-Panel, im selben Serienstandard wie die Dashboards zu
Energie, Industrie, Elektrofahrzeugen, Vertrieb und
Unfallschwerpunkten.

| Pfad | Inhalt |
|---|---|
| `prep.py` | Dateninventar: prüft die Zeilenzahlen gegen die veröffentlichten Werte |
| `build_star.py` | ETL: baut das Sternschema und `dashboard/data.json`, prüft jede Zahl |
| `data/star/` | Sternschema-CSVs, 3.919.015 Zeilen gesamt (plus generierte DimDate) |
| `dashboard/` | Web-Dashboard (`index.html`, `data.json`, `model.html`) und Power-BI-Paket (`powerbi/`) |
| `sql/queries.sql` | 12 SQL-Abfragen auf dem Sternschema |
| `notebooks/` | Notebook mit den Kennzahlen des Dashboards |
| `outputs/` | Excel-KPI-Arbeitsmappe |
| `DATA_DICTIONARY.md` | Datenwörterbuch aller Tabellen und Spalten |
| `PIPELINE.md` | Wie das Sternschema aus den Rohdaten gebaut wird |
| `test_db-master/` | Rohdatensatz (nur lokal, gitignored, 168 MB) |

## Build

```bash
python3 prep.py        # Rohdaten gegen die veröffentlichten Zahlen prüfen
python3 build_star.py  # Sternschema und dashboard/data.json neu bauen
```
