"""Produce a review queue for the sealed engwebp experiment without changing its edition."""
import argparse
from contextlib import closing
import csv
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

def issues(folder):
    val=json.loads((folder/"validation.json").read_bytes())
    rich=json.loads((folder/"structure/publisher-comparison.json").read_bytes())
    def issue(rule,location,description,expected,observed,evidence,action,severity="WARNING"):
        return dict(rule_id=rule,severity=severity,source_location=location,description=description,
                    expected=expected,observed=observed,evidence=evidence,recommended_resolution=action)
    with closing(sqlite3.connect((folder/"universal.sqlite").resolve().as_uri()+"?mode=ro",uri=True)) as db:
        def loc(i):
            return db.execute("SELECT b.code,c.label,v.label,p.locator FROM paragraphs p JOIN chapters c ON c.id=p.chapter_id JOIN books b ON b.id=c.book_id LEFT JOIN verses v ON v.paragraph_id=p.id WHERE p.id=?",(i,)).fetchone()
        for i in val["checks"]["empty_passages"]["paragraph_ids"]:
            l=loc(i)
            yield issue("TEXT.EMPTY",l,"Passage contains only whitespace or an empty string.","Inspect the source at this position.",
                        {"paragraph_id":i,"verse":l[2]},"universal.sqlite paragraphs and validation.json empty_passages",
                        "Retain the source position. Check whether it is an empty publisher verse or an anchor for a nonverse note.")
        for group in val["checks"]["repeated_text"]["identical_paragraph_groups"]:
            locations=[loc(i) for i in group]
            yield issue("TEXT.REPEATED",locations,"Different passage locations share exact reading text.",None,group,
                        "validation.json repeated_text","Compare the indicated publisher passages. Biblical repetitions can be intentional.")
    for book,row in rich["by_book"].items():
        for position,excerpt in row["grammar_errors"]:
            yield issue("USFM.RECOVERY",{"member":row["member"],"position":position},
                        "The grammar reported a recovery while constructing the rich reading projection.",
                        "Standards-compatible parse",excerpt,"structure/publisher-comparison.json by_book."+book,
                        "Inspect the original member and recovered USJ before approving a structured derivative.")
        if row["footnotes"]!=row["original_note_markers"]:
            yield issue("USFM.NOTE_COUNT",row["member"],"Source and USJ note counts differ.",row["original_note_markers"],
                        row["footnotes"],"source_notes and structure/publisher-comparison.json",
                        "Use the note's original byte range. The full database includes the lexically recovered note.")
    with (folder/"structure/publisher-differences.csv").open(encoding="utf-8-sig",newline="") as src:
        for i,row in enumerate(csv.DictReader(src),2):
            if row["category"]!="reading_difference":continue
            yield issue("READING.PUBLISHER_DIFFERENCE",[row["book"],row["chapter"],row["verse"]],
                        "The rich USFM reading differs from publisher VPL after whitespace comparison.",
                        {"publisher_utf8_sha256":sha256(row["publisher VPL"].encode()).hexdigest()},
                        {"usj_utf8_sha256":sha256(row["USJ reading text"].encode()).hexdigest()},
                        {"file":"structure/publisher-differences.csv","csv_record":i},
                        "Compare headings, poetry and the original source block. Retain the publisher VPL reading in the reader projection.")

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument("folder",type=Path);cli.add_argument("output",type=Path)
    opt=cli.parse_args()
    with opt.output.open("x",encoding="utf-8") as out:
        count=0
        for record in issues(opt.folder):
            out.write(json.dumps(record,ensure_ascii=False)+"\n");count+=1
    print(count,"review records")
