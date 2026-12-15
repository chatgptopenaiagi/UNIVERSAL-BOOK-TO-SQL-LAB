"""Paired CPU and CUDA benchmark using the production offline worker."""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import median

from .docling_intelligence import execute, settings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", nargs="+", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--profile", type=Path)
    parser.add_argument("--mode", choices=["standard", "granite"], default="standard")
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    if args.repeats < 2:
        parser.error("Use at least one cold and one warm conversion")
    args.output.mkdir(parents=True, exist_ok=False)
    report = []
    for index, src in enumerate(args.sources):
        pair = {}
        for device in ("cpu", "cuda"):
            dest = args.output/f"{index}-{device}"
            record = execute(src, dest, settings(args.profile, device=device, mode=args.mode), args.repeats)
            record["warm_median_seconds"] = median(record["timings_seconds"][1:])
            record["markdown_sha256"] = hashlib.sha256((dest/"reading.md").read_bytes()).hexdigest()
            pair[device] = record
        comparable = pair["cuda"]["device"] == "cuda" and bool(pair["cuda"]["stage_devices"])
        result = dict(source=src.name, source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
                      cpu=pair["cpu"], gpu=pair["cuda"], warm_speedup=(
                      pair["cpu"]["warm_median_seconds"]/pair["cuda"]["warm_median_seconds"] if comparable else None),
                      identical_markdown=pair["cpu"]["markdown_sha256"] == pair["cuda"]["markdown_sha256"])
        report.append(result)
        (args.output/"benchmark.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(src.name, "warm speedup", result["warm_speedup"], flush=True)


if __name__ == "__main__":
    main()

