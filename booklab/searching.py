"""Literal multilingual search with explicit scopes and a portable scan path."""
import re
import unicodedata


def norm(text,fold):
    text=unicodedata.normalize("NFC",text).casefold()
    if fold:
        text="".join(ch for ch in unicodedata.normalize("NFD",text) if not unicodedata.combining(ch))
    return text


def find(db,query,*,mode="phrase",field="reading",diacritics="folded",scopes=None,limit=100):
    if not query.strip() or len(query)>500:
        raise ValueError("Enter 1–500 search characters")
    expressions={"reading":("p.text",""),"footnotes":("n.text","JOIN footnotes n ON n.paragraph_id=p.id"),
                 "references":("n.reference_text","JOIN cross_references n ON n.paragraph_id=p.id")}
    value,extra=expressions[field]
    q=f"""SELECT p.id,{value} FROM paragraphs p JOIN chapters c ON p.chapter_id=c.id
         JOIN books b ON c.book_id=b.id JOIN editions e ON e.id=b.edition_id JOIN languages l ON l.id=e.language_id
         LEFT JOIN verses v ON v.paragraph_id=p.id {extra} WHERE 1=1"""
    args=[]
    for key,col in {"book":"b.code","chapter":"c.label","verse":"v.label","edition":"e.code","language":"l.tag"}.items():
        if scopes and scopes.get(key) is not None:
            q+=f" AND {col}=?"
            args.append(scopes[key])
    if mode=="fts":
        if field!="reading" or not db.execute("SELECT 1 FROM sqlite_schema WHERE name='PassageSearch'").fetchone():
            raise ValueError("This field or runtime requires word, phrase, prefix or partial search")
        return list(db.execute(q+" AND p.id IN (SELECT rowid FROM PassageSearch WHERE PassageSearch MATCH ?) ORDER BY p.id LIMIT ?",[*args,query,limit]))
    needle=norm(query.strip(),diacritics=="folded")
    pattern=re.escape(needle)
    if mode in {"word","prefix"}:pattern=r"(?<!\w)"+pattern
    if mode=="word":pattern+=r"(?!\w)"
    if mode=="phrase":pattern=r"(?<!\w)"+r"\s+".join(re.escape(w) for w in needle.split())+r"(?!\w)"
    match=re.compile(pattern)
    result=[]
    for i,text in db.execute(q+" ORDER BY p.id",args):
        if match.search(norm(text,diacritics=="folded")):
            result.append((i,text))
            if len(result)>=limit:break
    return result
