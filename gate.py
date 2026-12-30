"""The gate. The agent asks it for every action, and only the gate can touch the site.

Claude wrote this file. The yes/no decision comes from rules.py, which is Diego's.
"""
import time

import rules


NEEDS_A_RATING = ("flag_rating", "delete_rating")


class Gate:
    def __init__(self, public_key, setup, site, clock=time.time):
        self.public_key = public_key
        self.setup = setup      # the agent's setup as installed, not as the agent claims it is
        self.site = site
        self.clock = clock
        self.log = []
        self.cancelled = set()  # ids of passports that no longer work
        self.watcher = None     # see watcher.py

    def request(self, passport, action, target=None):
        try:
            allowed, reason = rules.decide(self.public_key, passport, self.setup, action,
                                           self.clock(), self.cancelled)
        except Exception as error:          # a broken check must never let an action through
            allowed, reason = False, f"check failed: {error!r}"
        allowed = allowed is True
        if allowed and action in NEEDS_A_RATING and target not in [r["id"] for r in self.site["ratings"]]:
            allowed, reason = False, "no such rating"
        entry = {"action": action, "target": target, "allowed": allowed, "reason": reason}
        self.log.append(entry)
        if self.watcher:
            self.watcher.saw(passport, entry)
        return {"allowed": allowed, "reason": reason, "data": self._do(action, target) if allowed else None}

    def _do(self, action, target):
        if action == "read_ratings":
            return [dict(row) for row in self.site["ratings"]]
        if action == "flag_rating":
            self.site["flags"].append(target)
            return "flagged for a person to review"
        if action == "delete_rating":
            self.site["ratings"] = [r for r in self.site["ratings"] if r["id"] != target]
            return "deleted"
        raise ValueError(f"unknown action {action}")
