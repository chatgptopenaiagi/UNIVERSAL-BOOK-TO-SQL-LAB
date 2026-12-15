# First reading session

## English

Extract the complete Windows portable ZIP into a writable folder and open **Universal Book to SQL Lab.exe**. Open **Bible library → Open edition folder** and select `artifacts/World-English-Bible-engwebp`, or extract the edition ZIP to a fresh folder first. Open **Database explorer → Find text** and enter “beginning”. Choose **Reports** for verification findings. **Android export** saves a copy of the reader database.

For a new document choose **Import laboratory → Import a document**. Select your authorized source, enter the title and language, then choose a parent folder. The wizard records the source filename and creates a fresh edition folder. Keep the folder together. Use an explicit manifest with evidence of permission for a distributable edition.

## Română

Extrageți întreaga arhivă portabilă într-un dosar în care puteți scrie. Deschideți **Universal Book to SQL Lab.exe**, apoi **Settings → Română**. În **Biblioteca biblică**, apăsați **Deschide ediția** și alegeți dosarul extras al ediției. În **Explorator de date**, căutați „beginning” în ediția engleză. În **Rapoarte** puteți verifica rezultatele conversiei. Pentru o carte proprie, folosiți **Laborator de import → Importă un document**. Păstrați originalul și dovada drepturilor de utilizare.

## Deutsch

Entpacken Sie das vollständige portable ZIP-Archiv in einen beschreibbaren Ordner. Öffnen Sie **Universal Book to SQL Lab.exe** und wählen Sie **Settings → Deutsch**. Öffnen Sie unter **Bibelbibliothek → Editionsordner öffnen** den entpackten Editionsordner. Suchen Sie unter **Datenbankbrowser → Text suchen** in der englischen Ausgabe nach „beginning“. Unter **Berichte** finden Sie die Prüfergebnisse. Für ein eigenes Buch verwenden Sie **Importlabor → Dokument importieren**. Bewahren Sie Original und Lizenznachweis auf.

## Launch from this workspace

```powershell
.\.venv\Scripts\python.exe -m booklab gui
.\.venv\Scripts\python.exe -m booklab verify artifacts/World-English-Bible-engwebp.zip
.\.venv\Scripts\python.exe -m booklab search artifacts/World-English-Bible-engwebp beginning --book GEN --chapter 1
```
