"""Command-line benchmark runner; outputs deterministic JSON."""
import argparse,json
from pathlib import Path
from .engine import benchmark
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",default="artifacts/benchmark.json")
    args=p.parse_args();result=benchmark();path=Path(args.out);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(f'{result["expectations_met"]}/{result["responses"]} fixture expectations matched')
    return 0 if result["expectations_met"]==result["responses"] else 1
if __name__=="__main__":raise SystemExit(main())
