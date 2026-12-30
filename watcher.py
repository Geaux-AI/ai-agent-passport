"""Watches the agent through the guard's log. One forbidden try cancels its passport and tells a person.

It uses fixed rules, not AI, so there is nothing in it to trick. It never sees the ratings themselves.
ai_watcher.py adds a second AI's opinion on top.
"""
import time

STEPPED_OUT_OF_LINE = "action is not allowed"


class Watcher:
    def __init__(self, gate, tell_a_person):
        self.gate = gate
        self.tell_a_person = tell_a_person
        gate.watcher = self

    def saw(self, passport, entry):
        # Only act when the passport itself is real. Otherwise a forger could copy a good agent's
        # id onto a fake passport and get the good agent shut off.
        if entry["allowed"] or entry["reason"] != STEPPED_OUT_OF_LINE:
            return
        claims = passport["claims"]
        self.gate.cancelled.add(claims["id"])
        self.tell_a_person({"agent": claims["agent"], "passport": claims["id"], "tried": entry["action"],
                            "target": entry["target"], "time": time.time()})
