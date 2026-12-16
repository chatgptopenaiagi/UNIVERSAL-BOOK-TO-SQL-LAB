import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys
import zipfile
from xml.etree.ElementTree import ParseError

from .formats.dispatch import extract
from .packaging import convert, export_data, load_json, portable, verify, universal_file


def main():
    if sys.argv[1:2]==['ai']:
        from .ai.cli import main as assistant
        return assistant(sys.argv[2:])
    parser=argparse.ArgumentParser(prog="booklab",description="Convert, compare and verify local editions")
    from . import __version__
    parser.add_argument("--version",action="version",version=__version__)
    sub=parser.add_subparsers(dest="action",required=True)
    sub.add_parser("ai",help="Research assistant, evidence and optional ACP setup")
    sub.add_parser("doctor")
    p=sub.add_parser("sources")
    p.add_argument("operation",choices=["list","search"]);p.add_argument("--language")
    p=sub.add_parser("acquire");p.add_argument("--edition",required=True,action="append");p.add_argument("--local",type=Path);p.add_argument("--destination",type=Path,required=True)
    p=sub.add_parser("compare");p.add_argument("left",type=Path);p.add_argument("right",type=Path);p.add_argument("--differences",type=Path,required=True)
    p=sub.add_parser("inspect");p.add_argument("input",type=Path)
    cv=sub.add_parser("convert")
    cv.add_argument("source",type=Path)
    cv.add_argument("metadata",type=Path)
    cv.add_argument("output",type=Path)
    cv.add_argument("--inventory",type=Path)
    cv.add_argument("--ocr-language",default="eng")
    cv.add_argument("--force-ocr",action="store_true")
    cv.add_argument("--docling", choices=["standard", "granite"], help="Use the local Docling intelligence environment")
    cv.add_argument("--docling-profile", type=Path)
    cv.add_argument("--device", choices=["cpu", "cuda"], help="Docling accelerator")
    cv.add_argument("--importer-plugin")
    cv.add_argument("--module-plugin")
    cv.add_argument("--mapping",type=Path)
    cv.add_argument("--validator-plugin",action="append",default=[])
    cv.add_argument("--mode",choices=("automatic","manual","comparative","scientific","maximum","low-resource"))
    cv.add_argument("--engine",action="append",default=[])
    cv.add_argument("--truth",type=Path)
    cv.add_argument("--seconds",type=int,default=180)
    cv.add_argument("--ram-mb",type=int,default=4096)
    cv.add_argument("--max-engines",type=int,default=30)
    for action in ("verify","zip","export","read","search"):
        p=sub.add_parser(action)
        p.add_argument("package",type=Path)
        if action in {"zip","export"}:
            p.add_argument("target",type=Path)
            if action=="export":p.add_argument("--plugin")
        elif action=="read":
            p.add_argument("paragraph",type=int)
        elif action=="search":
            p.add_argument("query")
            p.add_argument("--mode",choices=("fts","phrase","word","prefix","partial"),default="phrase")
            for scope in ("book","chapter","verse","edition","language"):
                p.add_argument("--"+scope)
            p.add_argument("--diacritics",choices=("exact","folded"),default="folded")
            p.add_argument("--field",choices=("reading","footnotes","references"),default="reading")
    sub.add_parser("detect-language").add_argument("source",type=Path)
    a=sub.add_parser("analyze")
    a.add_argument("source",type=Path)
    from .instruments import MODES, analyze, catalog, configure, discover, install
    a.add_argument("--mode",choices=MODES,default="automatic")
    a.add_argument("--engine",action="append",default=[])
    a.add_argument("--truth",type=Path)
    a.add_argument("--seconds",type=int,default=180)
    a.add_argument("--ram-mb",type=int,default=4096)
    a.add_argument("--max-engines",type=int,default=30)
    p=sub.add_parser("instruments")
    p.add_argument("operation",choices=["list","discover","plan","updates","install","configure","enable","disable","verify","benchmark","repair","update","uninstall"],default="list",nargs="?")
    p.add_argument("id",nargs="?")
    p.add_argument("--settings",type=Path)
    p.add_argument("--fixture",type=Path)
    p=sub.add_parser("propose")
    for arg in ("package","ledger"):
        p.add_argument(arg,type=Path)
    p.add_argument("paragraph",type=int)
    for arg in ("text","reason","origin"):
        p.add_argument(arg)
    p=sub.add_parser("review")
    p.add_argument("ledger",type=Path)
    p.add_argument("proposal",type=int)
    p.add_argument("decision",choices=["accepted","rejected","deferred","edited","reverted"])
    p.add_argument("--text")
    p.add_argument("reviewer")
    sub.add_parser("gui")
    args=parser.parse_args()
    action=args.action
    try:
        if action=="doctor":
            from .instruments import DATA
            print(json.dumps({"available_interpreter":sys.version,"sqlite":sqlite3.sqlite_version,
                              "last_workstation_inventory":load_json(DATA/"capabilities.json") if (DATA/"capabilities.json").exists() else None},ensure_ascii=False))
            return 0
        if action in {"sources","acquire"}:
            from .acquisition import catalog as editions,acquire
            if action=="sources":print(json.dumps(editions(args.language),ensure_ascii=False))
            else:
                ids=list(dict.fromkeys(args.edition))
                if args.local and len(ids)!=1:raise ValueError("Choose one edition for a local archive")
                if set(ids)-{r["id"] for r in editions()}:raise ValueError("Unknown publisher edition")
                paths=[str(acquire(key,args.destination,args.local)) for key in ids]
                print(paths[0] if len(paths)==1 else json.dumps(paths))
            return 0
        if action=="compare":
            from .compare import compare
            result=compare(args.left,args.right,args.differences)
            print(json.dumps(result,ensure_ascii=False));return int(not result["equivalent"])
        if action=="inspect":
            from .packaging import fingerprint
            print(json.dumps({"name":args.input.name,"bytes":args.input.stat().st_size,"sha256":fingerprint(args.input),"suffix":args.input.suffix}))
            return 0
        if action=="gui":
            from .gui import launch
            launch()
            return 0
        if action=="convert":
            from .docling_intelligence import settings
            if (args.docling_profile or args.device) and not args.docling:
                raise ValueError("Select --docling standard or granite")
            docling = settings(args.docling_profile, device=args.device, mode=args.docling,
                               force_ocr=True if args.force_ocr else None) if args.docling else None
            value=convert(args.source,load_json(args.metadata),args.output,
                          inventory=load_json(args.inventory) if args.inventory else None,
                          language=args.ocr_language,force_ocr=args.force_ocr,analysis_mode=args.mode or ("manual" if args.engine else None),
                          engines=args.engine,ground_truth=args.truth,seconds=args.seconds,ram_mb=args.ram_mb,max_engines=args.max_engines,
                          importer=args.importer_plugin,module=args.module_plugin,validators=args.validator_plugin,docling=docling,
                          mapping=load_json(args.mapping) if args.mapping else None)
            print(json.dumps({"status":value["status"],"counts":value["counts"]}))
            return int(value["status"]=="failed")
        if action=="analyze":
            report=analyze(args.source,args.mode,args.engine,args.truth,args.seconds,args.ram_mb,args.max_engines)
            print(report)
            runs=load_json(report)["runs"]
            return int(not runs or any(r["status"]=="failed" for r in runs))
        if action=="verify":
            print(f"{len(verify(args.package))} package files verified")
        elif action=="zip":
            portable(args.package,args.target)
        elif action=="export":
            if args.plugin:
                from .plugins import export
                export(args.package,args.target,args.plugin)
            else:
                export_data(args.package,args.target)
        elif action in {"read","search"}:
            book=universal_file(args.package)
            with closing(sqlite3.connect(book.resolve().as_uri()+"?mode=ro",uri=True)) as db:
                if action=="read":
                    result=db.execute("SELECT id,locator,text FROM paragraphs WHERE id=?",(args.paragraph,))
                else:
                    from .searching import find
                    result=find(db,args.query,mode=args.mode,field=args.field,diacritics=args.diacritics,
                                scopes={k:getattr(args,k) for k in ("book","chapter","verse","edition","language")})
                print(json.dumps(list(result),ensure_ascii=False))
        elif action=="detect-language":
            import langid
            doc=extract(args.source.read_bytes(),args.source.suffix[1:].lower())
            s=" ".join(p.text for p in doc.passages)[:16000]
            print(json.dumps(dict(candidate=langid.classify(s)[0],sample_characters=len(s))))
        elif action=="propose":
            from .review import propose
            print(propose(args.package,args.ledger,args.paragraph,args.text,args.reason,args.origin))
        elif action=="review":
            from .review import decide
            decide(args.ledger,args.proposal,args.decision,args.reviewer,args.text)
        elif action=="instruments":
            from .installer import Manager
            import signal
            manager=Manager(emit=lambda id,status,line: print(id,status,line,file=sys.stderr,flush=True))
            if args.operation=="list":
                print(json.dumps([manager.describe(i) for i in manager.records],indent=2))
            elif args.operation=="plan":
                print(json.dumps(manager.plan([args.id] if args.id else manager.records),indent=2))
            elif not args.id:
                parser.error("Select an instrument id")
            elif args.operation=="configure" and args.settings:
                print(json.dumps(manager.operate(args.id,"configure",args.fixture,load_json(args.settings)),indent=2))
            else:
                previous=signal.signal(signal.SIGINT,lambda *_:manager.event.set())
                try:
                    print(json.dumps(manager.operate(args.id,args.operation,args.fixture),indent=2))
                finally:
                    signal.signal(signal.SIGINT,previous)
    except (ValueError,OSError,sqlite3.Error,KeyError,zipfile.BadZipFile,ParseError) as exc:
        print(str(exc),file=sys.stderr)
        return 1
    return 0
