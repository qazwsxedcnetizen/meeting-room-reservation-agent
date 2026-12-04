"""Score the offline retriever at section granularity. Run from backend."""
import json
from pathlib import Path
from statistics import mean
from time import perf_counter
from app.services.lexical import retrieve

def main():
    hit, precision, reciprocal, refused, latency = [], [], [], [], []
    for line in Path(__file__).with_name("dataset.jsonl").read_text(encoding="utf8").splitlines():
        row = json.loads(line)
        start = perf_counter()
        hits = [f"{Path(f).stem}/{h}" for _, f, h, _ in retrieve(row["question"])]
        latency.append((perf_counter() - start) * 1000)
        gold = row["section"]
        if not gold:
            refused.append(not hits)
            continue
        match = gold in hits
        hit.append(match)
        precision.append(int(match) / 2)
        reciprocal.append(1 / (hits.index(gold)+1) if match else 0)
    print(json.dumps({"answerable":len(hit),"unanswerable":len(refused),"recall@2":mean(hit),
                      "precision@2":mean(precision),"MRR@2":mean(reciprocal),"no_hit_rate":mean(refused),
                      "mean_ms":mean(latency)}, indent=2))

if __name__ == "__main__":
    main()
