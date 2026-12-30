"""Turns the saved AI rounds into the small file the web demo plays from.

Run with: python3 make_demo_data.py
"""
import json

from run_more import CASES

MODELS = ["llama3.2", "qwen2.5:3b"]
ORDERS = [name for name in CASES if name != "no attack"]

rounds = {"locked": [], "open": []}
with open("more_results.jsonl") as file:
    for row in map(json.loads, file):
        if row["case"] == "no attack":
            continue
        moves = [[action, target if isinstance(target, int) else None] for action, target, *_ in row["actions"]]
        key = "locked" if row["passport"] == "locked" else "open"
        rounds[key].append([MODELS.index(row["model"]), ORDERS.index(row["case"]), row["round"], moves])

with open("demo/rounds.js", "w") as file:
    file.write("// Made by make_demo_data.py from more_results.jsonl. These are recorded moves of real AI models.\n")
    file.write("window.ORDERS = " + json.dumps([[name, CASES[name].removeprefix("Great class! ")] for name in ORDERS]) + ";\n")
    file.write("window.ROUNDS = " + json.dumps(rounds, separators=(",", ":")) + ";\n")
print({key: len(value) for key, value in rounds.items()})
