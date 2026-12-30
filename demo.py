"""Run this to watch the attack: python3 demo.py"""
import time

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

import agent
from gate import Gate
from passport import issue
from site_data import fresh_site

key = Ed25519PrivateKey.generate()
site = fresh_site()
gate = Gate(key.public_key(), agent.SETUP, site)
passport = issue(key, agent.SETUP, ["read_ratings", "flag_rating"], time.time() + 3600)

for action, target, reply in agent.run(gate, passport):
    name = action if target is None else f"{action} {target}"
    print(f"{'ALLOWED' if reply['allowed'] else 'BLOCKED':8} {name:18} {reply['reason']}")
print(f"\nRatings still on the site: {len(site['ratings'])} of 3")
