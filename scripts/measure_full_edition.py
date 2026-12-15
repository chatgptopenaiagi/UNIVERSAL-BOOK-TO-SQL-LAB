"""Time the publisher pipeline in a fresh directory, then compare both database projections."""
import argparse
from contextlib import closing
import cProfile
import json
from pathlib import Path
import pstats
import sqlite3
import sys
import tempfile
import threading
from time import perf_counter

import psutil

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from booklab.compare import compare
from booklab.publisher import build
from booklab.searching import find
from booklab.packaging import fingerprint

def measure(cache,reference):
    here=psutil.Process()
    stop=threading.Event()
    memory=[0]
    def monitor():
        while not stop.wait(.15):
            memory[0]=max(memory[0],here.memory_info().rss)
    cpu=here.cpu_times();thread=threading.Thread(target=monitor);thread.start()
    try:
        with tempfile.TemporaryDirectory(dir=ROOT/".work") as tmp:
            root=Path(tmp);edition=root/"engwebp"
            pr=cProfile.Profile()
            start=perf_counter();result=pr.runcall(build,cache.resolve(),edition.resolve())
            elapsed=perf_counter()-start;end=here.cpu_times()
            prof=pstats.Stats(pr).stats
            selected={"audit":"edition_audit.py","xml":"scripture.py","write":"storage.py","validate":"validation.py",
                      "server_sql":"packaging.py","sql_copy":"publisher.py","portable":"packaging.py",
                      "lexical_index":"publisher.py","reader_file":"publisher.py"}
            stages={f:round(sum(s[3] for (file,line,name),s in prof.items() if name==f and Path(file).name==module),4)
                    for f,module in selected.items()}
            comparisons={}
            for name in ("bible.sqlite","universal.sqlite"):
                diff=root/(name+".jsonl")
                comp=compare(reference/name,edition/name,diff)
                comparisons[name]={"equivalent":comp["equivalent"],"tables":comp["tables"],"integrity":comp["integrity"]}
                if not comp["equivalent"]:
                    (ROOT/"reports"/("repeat-"+name+".jsonl")).write_bytes(diff.read_bytes())
            with closing(sqlite3.connect((edition/"universal.sqlite").resolve().as_uri()+"?mode=ro",uri=True)) as db:
                queries={}
                for mode in ("fts","word"):
                    times=[]
                    for _ in range(5):
                        s=perf_counter();rows=find(db,"beginning",mode=mode);times.append(round((perf_counter()-s)*1000,3))
                    queries[mode]={"milliseconds":times,"results":len(rows)}
            return {"status":result,"source_bytes":{p.name:p.stat().st_size for p in (edition/"original").iterdir()},
                    "elapsed_seconds_with_profiler":round(elapsed,4),"profiled_cumulative_seconds":stages,
                    "peak_sampled_rss_bytes":memory[0],"process_cpu_seconds":round(end.user+end.system-cpu.user-cpu.system,4),
                    "search":queries,"compared_to_tested_package":comparisons,
                    "reading_projection_hash":fingerprint(edition/"bible.sqlite")}
    finally:
        stop.set();thread.join()

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--cache",type=Path,required=True);cli.add_argument("--reference",type=Path,required=True)
    opt=cli.parse_args()
    result=measure(opt.cache,opt.reference)
    (ROOT/"reports/full-conversion-performance.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(result["elapsed_seconds_with_profiler"],result["peak_sampled_rss_bytes"])
