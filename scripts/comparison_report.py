"""Recompute comparative evidence from existing independent worker outputs."""
import argparse
import itertools
from pathlib import Path
from booklab.instruments import compare_pair
from booklab.packaging import load_json,save_json,fingerprint

def summarize(path, truth=None):
    info=load_json(path)
    root=path.parent
    values={r["id"]:load_json(root/r["id"]/"result.json") for r in info["runs"] if r["status"]=="completed"}
    pairs=[]
    if truth:
        for id,value in values.items():
            if "text" in value:
                pairs.append(dict(left="ground truth",right=id,**compare_pair(dict(text=truth.read_bytes().decode()),value)))
    for a,b in itertools.combinations(values,2):
        if "text" in values[a] and "text" in values[b]:
            pairs.append(dict(left=a,right=b,**compare_pair(values[a],values[b])))
    return dict(source=info["source_name"],source_sha256=info["source_sha256"],
                ground_truth_sha256=fingerprint(truth) if truth else None,
                runs=info["runs"],comparisons=pairs)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for arg in ("bible","ocr","truth","output"):
        p.add_argument(arg,type=Path)
    opt=p.parse_args()
    save_json(opt.output,dict(bible=summarize(opt.bible),ocr=summarize(opt.ocr,opt.truth)))
