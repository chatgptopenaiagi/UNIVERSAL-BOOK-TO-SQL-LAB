# Citirea documentelor cu Docling pe GPU

În aplicația Windows x64, deschideți **Laborator de import → Instalează Docling GPU** și confirmați descărcarea. Mediul Python și modelele au un dosar separat. Rezervați 12 GiB pentru instalare. În aplicația distribuită, dosarul se alege din **Settings → Instrument Installation Directory**. După descărcare, documentele sunt procesate local.

Pentru PDF și imagini, **Docling OCR și structură** extrage textul, ordinea de lectură și tabelele. Motorul RapidOCR folosește un model pentru alfabetul latin. Fișierele EPUB și DOCX sunt citite pe CPU folosind structura internă. **Lectură vizuală Granite** interpretează câte o pagină PDF sau o imagine. Când memoria GPU este insuficientă, aplicația reîncearcă pe CPU și înregistrează motivul.

Ediția păstrează originalul și include baza SQLite, scripturile pentru PostgreSQL și SQL Server, `docling.json`, `reading.md` și jurnalul `docling-run.json`. Comparați valorile numerice și diacriticele cu originalul înainte de a accepta corecturi. [Ghid tehnic și măsurători](../DOCLING_GPU.md)

Pe RTX 3050 cu 6 GB, accelerarea la procesări repetate a fost de 7,07× pentru scanare, 5,14× pentru PDF-ul cu tabele și 4,38× pentru pagina citită cu Granite. OCR a modificat diacritice românești și litera germană ß. [Rezultate și text de referință](../../reports/DOCLING-GPU.md)
