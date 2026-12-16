"""Resolve native edition locators to local source coordinates when defined."""

import json
from pathlib import Path
import re
from .research import reader


def coordinates(edition, paragraph):
    with reader(edition) as db:
        row = db.execute(
            "SELECT p.locator,s.filename,s.media_format FROM paragraphs p JOIN sources s ON s.id=p.source_id WHERE p.id=?",
            (paragraph,),
        ).fetchone()
        if row is None:
            raise ValueError("Paragraph missing")
        locator, name, fmt = row
        spans = db.execute(
            """SELECT m.filename,b.byte_start,b.byte_end FROM verses v JOIN verse_blocks vb ON vb.verse_id=v.id
        JOIN source_blocks b ON b.id=vb.block_id JOIN source_members m ON m.id=b.member_id WHERE v.paragraph_id=? ORDER BY b.byte_start LIMIT 50""",
            (paragraph,),
        ).fetchall()
    result = dict(source_name=name, format=fmt, locator=locator, byte_spans=spans)
    ref = re.fullmatch(r"#/(texts|tables|pictures)/(\d+)", locator)
    data = Path(edition) / "docling.json"
    if ref and data.is_file() and data.stat().st_size <= 64 * 1024**2:
        objects = json.loads(data.read_bytes()).get(ref[1], [])
        n = int(ref[2])
        if n < len(objects) and objects[n].get("self_ref") == locator:
            result["pages"] = sorted(
                {
                    p["page_no"]
                    for p in objects[n].get("prov", [])
                    if type(p.get("page_no")) is int
                }
            )
    page = re.fullmatch(r"(?:page[: -]?|p)(\d+)(?:[.:/#].*)?", locator, re.I)
    if fmt.lower() == "pdf" and page:
        result["pages"] = [int(page[1])]
    return result
