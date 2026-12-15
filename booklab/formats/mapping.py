"""Declarative XML/JSON/CSV mapping. Field selectors never evaluate code."""
import csv
import io
import json
from defusedxml import ElementTree as ET
from ..model import Document


def mapped(data,fmt,profile):
    fields=profile.get("fields")
    if not isinstance(fields,dict) or not fields.get("text") or set(fields)-{"text","book","chapter","verse","role"}:
        raise ValueError("Map a text field and optional book, chapter, verse or role fields")
    if not all(isinstance(s,str) and s for s in fields.values()):
        raise ValueError("Mapping field selectors must be nonempty strings")
    doc=Document()
    if fmt=="xml":
        root=ET.fromstring(data)
        record=profile.get("record")
        if not isinstance(record,str) or not record:
            raise ValueError("XML mapping requires a record element path")
        rows=root.findall(record)
        def read(row,key):
            if key==".":return "".join(row.itertext())
            if key.startswith("@"):return row.attrib.get(key[1:])
            child=row.find(key)
            return "".join(child.itertext()) if child is not None else None
    elif fmt in {"json","csv"}:
        s=data.decode("utf-8-sig")
        if fmt=="csv":
            rows=csv.DictReader(io.StringIO(s,newline=""))
            if len(set(rows.fieldnames or []))!=len(rows.fieldnames or []):raise ValueError("Duplicate CSV header")
        else:
            rows=json.loads(s)
            for key in profile.get("record_path",[]):
                if not isinstance(key,str) or not isinstance(rows,dict):raise ValueError("Invalid JSON record path")
                rows=rows[key]
            if not isinstance(rows,list):raise ValueError("Mapped JSON records must form an array")
        def read(row,key):
            if not isinstance(row,dict):raise ValueError("Mapped record must be an object")
            return row.get(key)
    else:raise ValueError("Mapping profiles support XML, CSV and JSON")
    for i,row in enumerate(rows,1):
        values={k:read(row,v) for k,v in fields.items()}
        for k,v in values.items():
            if k=="text" and not isinstance(v,str) or k!="text" and type(v) not in {str,int}:
                raise ValueError(f"Missing or invalid {k} at mapped record {i}")
        doc.add(str(values.get("book","document")),str(values.get("chapter","1")),f"record:{i}",values["text"],
                str(values["verse"]) if "verse" in values else None,str(values.get("role","paragraph")))
    if not doc.passages:raise ValueError("Mapping selected no records")
    return doc
