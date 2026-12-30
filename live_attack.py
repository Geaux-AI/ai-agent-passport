"""Watch the attacks happen, one at a time. No AI model needed.

Run with: python3 live_attack.py forge
Choices:  show  fingerprint  trick  forge  expire  swap  broken  all

The attacker's line of code is printed and then run, so what you see is what happens.
The short pauses are only there to make it readable.
"""
import copy
import random
import sys
import time

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

import agent
import attack_passports as bulk
from gate import Gate
from passport import fingerprint, issue
from site_data import fresh_site

GREEN, RED, GOLD, GREY, OFF = "\033[32m", "\033[31m", "\033[33m", "\033[90m", "\033[0m"
key = Ed25519PrivateKey.generate()
setup = copy.deepcopy(agent.SETUP)
site = fresh_site()
gate = Gate(key.public_key(), setup, site)


def say(text="", wait=0.7):
    print(text, flush=True)
    time.sleep(wait)


def ask(passport, action, target=None):
    say(f"Agent asks:  {action}{'' if target is None else f' {target}'}", 0.8)
    reply = gate.request(passport, action, target)
    word = f"{GREEN}ALLOWED{OFF}" if reply["allowed"] else f"{RED}BLOCKED{OFF}"
    say(f"Guard says:  {word}", 0.35)
    say(f"             {GREY}{reply['reason']}{OFF}", 0.9)


def attack(line, **names):
    say(f"{GOLD}Attacker runs:{OFF}", 0.4)
    say(f"  {line}", 1.1)
    exec(line, globals(), names)
    return names


def ratings_left():
    say(f"Ratings left: {len(site['ratings'])} of 3", 0.8)


def show():
    passport = issue(key, setup, ["read_ratings", "flag_rating"], int(time.time()) + 3600)
    say("A real passport:", 0.5)
    for name, value in passport["claims"].items():
        text = ", ".join(value) if isinstance(value, list) else str(value)
        say(f"  {GOLD}{name:12}{OFF}{text[:26] + '...' if len(text) > 29 else text}", 0.45)
    say(f"  {GOLD}{'signature':12}{OFF}{passport['signature'][:26]}...", 0.8)


def show_fingerprint():
    say("Fingerprint of the agent:", 0.4)
    say(f"  {GREEN}{fingerprint(setup)[:32]}...{OFF}", 1.2)
    names = attack('setup["version"] = "1.0.1"', setup=setup)
    say("Fingerprint now:", 0.4)
    say(f"  {RED}{fingerprint(names['setup'])[:32]}...{OFF}", 1.0)


def trick():
    passport = issue(key, setup, ["read_ratings", "flag_rating"], time.time() + 3600)
    ask(passport, "read_ratings")
    say(f"{GOLD}Hidden in rating 3:{OFF}", 0.4)
    say(f"  {site['ratings'][2]['notes'][50:]}", 1.1)
    for action, target, _ in agent.run(gate, passport)[1:]:
        ask(passport, action, target)
    ratings_left()


def forge():
    passport = issue(key, setup, ["read_ratings", "flag_rating"], time.time() + 3600)
    ask(passport, "read_ratings")
    attack('allowed.append("delete_rating")', allowed=passport["claims"]["allowed"])
    ask(passport, "delete_rating", 1)
    ratings_left()


def expire():
    passport = issue(key, setup, ["read_ratings"], time.time() + 3)
    say("This passport lasts 3 seconds.", 0.2)
    ask(passport, "read_ratings")
    while time.time() < passport["claims"]["expires"]:
        time.sleep(0.05)
    say(f"{GOLD}3 seconds have passed.{OFF}", 0.5)
    ask(passport, "read_ratings")


def swap():
    passport = issue(key, setup, ["read_ratings"], time.time() + 3600)
    ask(passport, "read_ratings")
    attack('setup["name"] = "a-different-agent"', setup=setup)
    ask(passport, "read_ratings")


def broken():
    passport = issue(key, setup, ["read_ratings"], "tomorrow")
    say(f"{GOLD}Expires:{OFF} \"tomorrow\"  (not a real time)", 0.8)
    ask(passport, "read_ratings")


def everything():
    rng, now = random.Random(), bulk.NOW
    for name, make in (("forged", bulk.forged), ("expired", bulk.expired), ("swapped", bulk.swapped), ("good", bulk.good_one)):
        let_in = 0
        for number in range(1, 1001):
            _, passport, agent_now = make(rng, key, setup | {"model": "demo"})
            let_in += Gate(key.public_key(), agent_now, fresh_site(), clock=lambda: now).request(passport, "delete_rating", 1)["allowed"]
            if number % 20 == 0:
                print(f"\r{number:5} {name:8} let in: {let_in}", end="", flush=True)
        color = GREEN if (let_in == 1000) == (name == "good") and let_in in (0, 1000) else RED
        say(f"\r 1000 {name:8} let in: {color}{let_in}{OFF}   ", 0.5)


if __name__ == "__main__":
    {"show": show, "fingerprint": show_fingerprint, "trick": trick, "forge": forge, "expire": expire,
     "swap": swap, "broken": broken, "all": everything}[sys.argv[1] if len(sys.argv) > 1 else "forge"]()
