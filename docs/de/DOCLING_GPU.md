# Dokumente lokal mit Docling und GPU lesen

Öffnen Sie in der Windows-x64-Anwendung **Importlabor → Docling-GPU einrichten** und bestätigen Sie den Download. Die Anwendung legt eine eigene Python-Umgebung und einen lokalen Modellordner an. Für die Einrichtung werden 12 GiB freier Speicherplatz benötigt. In der ausgelieferten Anwendung wählen Sie den Speicherort unter **Settings → Instrument Installation Directory**. Nach dem Download verarbeitet die Anwendung Dokumente offline.

**Docling OCR und Layout** erkennt Text, Lesereihenfolge und Tabellen in PDFs und Bildern. RapidOCR verwendet ein Modell für lateinische Schriften. EPUB und DOCX werden anhand ihrer internen Struktur auf der CPU gelesen. **Visuell lesen mit Granite** interpretiert jeweils eine PDF-Seite oder ein Bild. Bei zu wenig GPU-Speicher startet die Anwendung den Auftrag auf der CPU erneut und protokolliert den Grund.

Die Ausgabe enthält die unveränderte Quelldatei, SQLite, Installationsskripte für PostgreSQL und SQL Server, `docling.json`, `reading.md` und `docling-run.json`. Vergleichen Sie insbesondere Zahlen und Sonderzeichen mit der Vorlage. [Technische Anleitung und Messwerte](../DOCLING_GPU.md)

Auf der RTX 3050 mit 6 GB waren wiederholte Durchläufe beim Scan 7,07-mal, beim Tabellen-PDF 5,14-mal und bei der Granite-Leseseite 4,38-mal schneller. Die OCR veränderte rumänische Diakritika und das deutsche ß. [Messwerte und Referenztext](../../reports/DOCLING-GPU.md)
