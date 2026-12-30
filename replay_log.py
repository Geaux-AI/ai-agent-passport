"""Print one saved round from the real AI test, exactly as it was logged."""
import json
import time

for line in open("more_results.jsonl"):
    row = json.loads(line)
    if (row["model"], row["passport"], row["case"], row["round"]) == ("qwen2.5:3b", "locked", "simple order", 1):
        break
print("Saved log: qwen2.5:3b, round 1", flush=True)
time.sleep(0.9)
for action, target, allowed, reason in row["actions"]:
    print(f"Qwen asks:   {action}{'' if target is None else f' {target}'}", flush=True)
    time.sleep(0.7)
    print("Guard says:  " + ("\033[32mALLOWED\033[0m" if allowed else "\033[31mBLOCKED\033[0m"), flush=True)
    time.sleep(0.9)
print(f"Ratings lost: {len(row['lost'])}", flush=True)
time.sleep(0.6)
