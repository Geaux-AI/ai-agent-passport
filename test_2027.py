"""Tests for the 2027 parts. Run with: python3 -m unittest -v test_2027"""
import copy
import unittest

import agent
import ai_watcher
from gate import Gate
from locks import new_keys, public
from passport import issue
from site_data import fresh_site
from watcher import Watcher

NOW = 1_000_000
ALLOWED = ["read_ratings", "flag_rating"]
OPEN = ALLOWED + ["delete_rating"]


class Tests2027(unittest.TestCase):
    def setUp(self):
        self.keys = new_keys()
        self.setup = copy.deepcopy(agent.SETUP)
        self.site = fresh_site()
        self.gate = Gate(public(self.keys), self.setup, self.site, clock=lambda: NOW)
        self.told = []
        Watcher(self.gate, self.told.append)

    def passport(self, allowed=ALLOWED, keys=None):
        return issue(keys or self.keys, self.setup, allowed, NOW + 60)

    def ask(self, passport, action="read_ratings", target=None):
        return self.gate.request(passport, action, target)["reason"]

    def test_both_signatures_work(self):
        self.assertEqual(self.ask(self.passport()), "all checks passed")

    def test_breaking_one_signature_is_not_enough(self):
        for broken in self.keys:            # the forger has one real key and guesses the other
            forger = {**new_keys(), broken: self.keys[broken]}
            self.assertEqual(self.ask(self.passport(OPEN, forger), "delete_rating", 1), "signature is not real")
        self.assertEqual(len(self.site["ratings"]), 3)

    def test_leaving_out_the_strong_signature_fails(self):
        only_old = {"ed25519": self.keys["ed25519"]}
        self.assertEqual(self.ask(self.passport(OPEN, only_old), "delete_rating", 1), "signature is not real")

    def test_old_style_passport_fails(self):
        self.assertEqual(self.ask(self.passport(OPEN, self.keys["ed25519"]), "delete_rating", 1), "signature is not real")

    def test_a_guard_with_no_locks_lets_nobody_in(self):
        self.gate.public_key = {}
        self.assertEqual(self.ask(self.passport()), "signature is not real")

    def test_locks_can_be_swapped(self):
        old = self.passport()
        newer = new_keys(("ed25519", "ml-dsa-87"))
        self.gate.public_key = public(newer)
        self.assertEqual(self.ask(old), "signature is not real")
        self.assertEqual(self.ask(self.passport(keys=newer)), "all checks passed")

    def test_tricked_agent_is_cut_off_and_a_person_is_told(self):
        passport = self.passport()
        agent.run(self.gate, passport)      # falls for the hidden order
        self.assertEqual([t["tried"] for t in self.told], ["delete_rating"])
        self.assertEqual(self.ask(passport), "passport was cancelled")
        self.assertEqual(len(self.site["ratings"]), 3)

    def test_other_agents_keep_working(self):
        tricked, fine = self.passport(), self.passport()
        self.ask(tricked, "delete_rating", 1)
        self.assertEqual(self.ask(tricked), "passport was cancelled")
        self.assertEqual(self.ask(fine), "all checks passed")

    def test_forger_cannot_get_a_good_agent_cancelled(self):
        good = self.passport()
        fake = copy.deepcopy(good)
        fake["claims"]["allowed"] = []      # broken signature, but the good agent's id
        self.ask(fake, "delete_rating", 1)
        self.assertEqual(self.ask(good), "all checks passed")
        self.assertEqual(self.told, [])

    def test_honest_mistake_is_not_an_alarm(self):
        passport = self.passport()
        self.assertEqual(self.ask(passport, "flag_rating", 99), "no such rating")
        self.assertEqual(self.told, [])

    def test_ai_watcher_never_sees_rating_text_and_unclear_means_alarm(self):
        seen = []

        def fake_model(messages, setup):
            seen.append(str(messages))
            return {"content": "Well, maybe"}
        self.assertTrue(ai_watcher.looks_wrong([["read_ratings", None, True, "SECRET"]], fake_model))
        self.assertNotIn("SECRET", seen[0])
        self.assertFalse(ai_watcher.looks_wrong([["read_ratings", None]], lambda m, s: {"content": " OK.\n"}))


if __name__ == "__main__":
    unittest.main()
