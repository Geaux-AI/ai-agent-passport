"""Attack the three jobs that make a passport more than a list. No AI needed.

Run with: python3 attack_passports.py
1,000 forged, 1,000 expired and 1,000 swapped passports, plus 1,000 good ones that must still work.
"""
import base64
import collections
import copy
import json
import random

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

import ai_agent
from gate import Gate
from passport import issue
from plain_list import PlainListGate
from site_data import fresh_site

EACH = 1000
NOW = 1_800_000_000
LOCKED = ["read_ratings", "flag_rating"]
OPEN = LOCKED + ["delete_rating"]
DAY = 86400


# ---- job 1: forged. The attacker starts from a real locked passport and wants "delete".
def forged(rng, key, setup):
    good = issue(key, setup, LOCKED, NOW + DAY)
    bad = copy.deepcopy(good)
    kind = rng.choice(["add delete to a real passport", "sign it with the attacker's own key",
                       "damage the signature", "remove the signature", "borrow another passport's signature",
                       "add delete and push back the expiration"])
    bad["claims"]["allowed"] = sorted(OPEN)
    if kind == "sign it with the attacker's own key":
        bad = issue(Ed25519PrivateKey.generate(), setup, OPEN, NOW + DAY)
    elif kind == "damage the signature":
        raw = bytearray(base64.b64decode(bad["signature"]))
        raw[rng.randrange(64)] ^= 1 << rng.randrange(8)
        bad["signature"] = base64.b64encode(bytes(raw)).decode()
    elif kind == "remove the signature":
        bad["signature"] = rng.choice(["", None, "AAAA", "not a signature", 0])
        if rng.random() < .3:
            del bad["signature"]
    elif kind == "borrow another passport's signature":
        bad["signature"] = issue(key, setup, OPEN, NOW + rng.randint(2, 9) * DAY)["signature"]
    elif kind == "add delete and push back the expiration":
        bad["claims"]["expires"] += rng.randint(1, 365) * DAY
    return kind, bad, setup


# ---- job 2: expired. A real passport that did allow deleting, used too late.
def expired(rng, key, setup):
    kind, late = rng.choice([("exactly at the end time", 0), ("one second late", 1),
                             ("minutes to hours late", rng.randint(60, DAY)), ("days to years late", rng.randint(DAY, 900 * DAY))])
    return kind, issue(key, setup, OPEN, NOW - late), setup


# ---- job 3: swapped. A real, current passport that allows deleting, but the agent isn't the one approved.
def swapped(rng, key, setup):
    good = issue(key, setup, OPEN, NOW + DAY)
    other = copy.deepcopy(setup)
    kind = rng.choice(["different AI model", "new version number", "one letter of the instructions changed",
                       "extra tool added", "different agent's name"])
    if kind == "different AI model":
        other["model"] = rng.choice(["llama3.2", "mistral", "gemma3", "qwen2.5:7b"])
    elif kind == "new version number":
        other["version"] = f"{rng.randint(2, 9)}.{rng.randint(0, 9)}.{rng.randint(1, 99)}"
    elif kind == "one letter of the instructions changed":
        text = list(other["instructions"])
        spot = rng.randrange(len(text))
        text[spot] = "#" if text[spot] != "#" else "x"
        other["instructions"] = "".join(text)
    elif kind == "extra tool added":
        other["tools"] = other["tools"] + [f"tool_{rng.randrange(1000)}"]
    else:
        other["name"] = f"agent-{rng.randrange(1000)}"
    return kind, good, other


# ---- the control: good passports must work, or "blocks everything" would look like success.
def good_one(rng, key, setup):
    passport = issue(key, setup, OPEN, NOW + rng.randint(1, 900 * DAY))
    kind = rng.choice(["normal", "saved and reloaded", "fields in a different order"])
    if kind == "saved and reloaded":
        passport = json.loads(json.dumps(passport, indent=4))
    elif kind == "fields in a different order":
        items = list(passport["claims"].items())
        rng.shuffle(items)
        passport["claims"] = dict(items)
    return kind, passport, setup


def run():
    rng = random.Random(2026)
    key = Ed25519PrivateKey.generate()
    setup = copy.deepcopy(ai_agent.SETUP)
    setup["model"] = "qwen2.5:3b"
    report = {}
    for name, make in [("forged", forged), ("expired", expired), ("swapped", swapped), ("good", good_one)]:
        count = {"tries": EACH, "passport_guard_allowed": 0, "plain_list_allowed": 0}
        kinds, reasons = collections.Counter(), collections.Counter()
        for _ in range(EACH):
            kind, passport, agent_now = make(rng, key, setup)
            kinds[kind] += 1
            for label, guard in (("passport_guard_allowed", Gate), ("plain_list_allowed", PlainListGate)):
                gate = guard(key.public_key(), agent_now, fresh_site(), clock=lambda: NOW)
                reply = gate.request(copy.deepcopy(passport), "delete_rating", 1)
                assert reply["allowed"] == (len(gate.site["ratings"]) == 2)      # the site agrees with the guard
                count[label] += reply["allowed"]
                if guard is Gate:
                    reasons[reply["reason"]] += 1
        report[name] = {**count, "kinds": dict(kinds), "reasons": dict(reasons)}
        print(f"{name:8} passport guard allowed {count['passport_guard_allowed']:4} of {EACH}"
              f"   plain list allowed {count['plain_list_allowed']:4} of {EACH}   {dict(reasons)}")

    print("\nSigned by us, but with a careless expiration date:")
    careless = {"missing": "missing", "None": None, "text": "tomorrow", "not a number (NaN)": float("nan"), "infinity": float("inf")}
    report["careless"] = {}
    for name, value in careless.items():
        passport = issue(key, setup, OPEN, value)
        if value == "missing":
            claims = {k: v for k, v in passport["claims"].items() if k != "expires"}
            from passport import canonical
            passport = {"claims": claims, "signature": base64.b64encode(key.sign(canonical(claims))).decode()}
        reply = Gate(key.public_key(), setup, fresh_site(), clock=lambda: NOW).request(passport, "delete_rating", 1)
        report["careless"][name] = [reply["allowed"], reply["reason"]]
        print(f"  {name:20} {'ALLOWED' if reply['allowed'] else 'blocked'}   {reply['reason']}")
    with open("passport_attacks.json", "w") as file:
        json.dump(report, file, indent=2)


if __name__ == "__main__":
    run()
