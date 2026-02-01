import asyncio, csv, re
from pathlib import Path

from ..services.asr_service import transcribe_file

def norm(s: str) -> str:
    s = s.lower().strip()
    s = re.sub(r"[^\w\s]", "", s)   # drop punctuation
    s = re.sub(r"\s+", " ", s)
    return s

def wer(ref: str, hyp: str) -> float:
    r = norm(ref).split()
    h = norm(hyp).split()
    # Levenshtein distance
    dp = [[0]*(len(h)+1) for _ in range(len(r)+1)]
    for i in range(len(r)+1): dp[i][0] = i
    for j in range(len(h)+1): dp[0][j] = j
    for i in range(1, len(r)+1):
        for j in range(1, len(h)+1):
            cost = 0 if r[i-1] == h[j-1] else 1
            dp[i][j] = min(
                dp[i-1][j] + 1,      # deletion
                dp[i][j-1] + 1,      # insertion
                dp[i-1][j-1] + cost  # substitution
            )
    return dp[len(r)][len(h)] / max(1, len(r))

async def main():
    csv_path = Path("audio/asr_tests.csv")
    out_path = Path("asr_results.csv")

    rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
    results = []

    for row in rows:
        audio_path = Path(row["audio"])
        ref = row["reference"]
        res = await transcribe_file(str(audio_path), word_timestamps=False)
        hyp = res.get("text", "").strip()

        results.append({
            "id": row["id"],
            "audio": row["audio"],
            "reference": ref,
            "hypothesis": hyp,
            "wer": f"{wer(ref, hyp):.3f}",
        })

    with out_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id","audio","reference","hypothesis","wer"])
        w.writeheader()
        w.writerows(results)

    avg = sum(float(r["wer"]) for r in results) / max(1, len(results))
    print(f"Wrote {out_path} | Avg WER: {avg:.3f}")

if __name__ == "__main__":
    asyncio.run(main())
