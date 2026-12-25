"""Check the release manifest and the published run records without invoking any model."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parent
EXP = ROOT / "experiments"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    for line in (ROOT / "SHA256SUMS.txt").read_text().splitlines():
        digest, name = line.split("  ", 1)
        assert digest == sha(ROOT / name), name
    for protocol in ("initial", "flash-solo"):
        total = 0
        for case in ("L1", "L2", "L3"):
            run = EXP / protocol / case
            record = json.loads((run / "trace.json").read_text(encoding="utf8"))
            assert sha(ROOT / "inputs" / (case + ".zip")) == record["input_sha256"]
            turns = record["turns"]
            assert record["case"] == case and len(turns) <= record["turn_limit"]
            assert all(t["model"] == "deepseek-flash" for t in turns)
            assert record["total_tokens"] == sum(t["usage"]["total_tokens"] for t in turns)
            total += record["total_tokens"]
        print(protocol, total, "tokens")
    scores = [json.loads((EXP / n / "results.json").read_text()) for n in ("score","rescore")]
    assert scores[0] == scores[1]
    expected = {(c["id"], t) for c in json.loads((ROOT / "grader/index.json").read_text())
                for t in c["tests"].values()}
    assert {(r["case"],r["test"]) for r in scores[0]} == expected
    for row in scores[0]:
        for n in ("score","rescore"):
            log = (EXP / n / row["log"]).read_text(encoding="utf8")
            assert row["test"] in log
            assert log.splitlines()[0] == {"PASS":"exit=0","FAIL":"exit=1","TIMEOUT":"exit=124"}[row["status"]]
    print("OK: matching scores for",len(expected),"case/test pairs")


if __name__ == "__main__":
    main()
