# KI-Forschungsassistent

Öffnen Sie **AI RESEARCH ASSISTANT** und wählen Sie **Deutsch**. Der Modus **classic** ermöglicht lokale Konvertierung und Lektüre ohne Konto, Internet oder Node.js. Wählen Sie **assisted**, öffnen Sie eine geprüfte Ausgabe und fragen Sie „Wie viele Kapitel hat dieses Buch?“. Mit **Plan prüfen** sehen Sie den vorgesehenen Datenbankzugriff. **Starten** führt die Abfrage aus. Im Modus **agent** kann das Modell mehrere Arbeitsschritte vorschlagen. Sie prüfen den Plan vor der Ausführung.

## Einrichtung und Datenschutz

Unter **KI einrichten** installiert **Install AI components** den optionalen Codex-ACP-Adapter im Datenordner des Labors. **Check connection** prüft die Protokollverbindung. **Sign in** bietet die vom Adapter gemeldeten Anmeldeverfahren an. Verwenden Sie Ihr eigenes Konto. Eine erfolgreiche Softwareinstallation bestätigt zunächst die Protokollverbindung. Der Zugang zu einem Modell hängt vom jeweiligen Anbieter ab.

Für lokale Recherche wählen Sie **Ausgabe wählen** und **Bibliothek durchsuchen**. Treffer enthalten Ausgabe, Kapitel, Absatz und SHA-256-Prüfsumme. Eine Trefferbegrenzung wird je Ausgabe vermerkt. Über **Textstelle auswählen** können Sie ein Zitat am Originaltext prüfen.

Für eine Interpretation oder Übersetzung geben Sie die Frage und den gewünschten Auszug ein. Vor dem Senden zeigt die Anwendung Anbieter, Modell und den genauen Inhalt. Sie können den Kontext ändern oder abbrechen. Ein gehosteter Dienst benötigt eine Verbindung und kann eigene Gebühren erheben.

## Prüfung und Berichte

OCR-Vorschläge werden mit der ursprünglichen Textstelle in einem separaten Prüfprotokoll gespeichert. Ein Mensch entscheidet über die Annahme. Der Originaltext bleibt erhalten. **Forschungsbericht erstellen** exportiert nachgeprüfte Zitate. PDF, DOCX, HTML, Markdown, TXT, JSON und CSV stehen als Ausgabeformate zur Verfügung. Unter **KI-Aktivität** sehen Sie Ergebnisse und Fehler. Eine laufende Operation kann ihre aktuelle Verarbeitungsstufe noch abschließen.

Ein lokal gestartetes Modell mit kompatibler Responses-API lässt sich über **Local provider** mit Loopback-Port und Modellkennung verbinden. Die Android-Begleitanwendung liest weiterhin die exportierte `bible.sqlite`.

[Installationsanleitung](INSTALLATION_MANAGER.md) · [Technische Schnittstelle auf Englisch](../ENGINE-API.md)
