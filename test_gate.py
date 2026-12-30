"""Run with: python3 -m unittest -v

Claude wrote the setup and tests 1, 4, 5 and 6. Diego completed tests 2 and 3 with help from Claude.
"""
import copy
import unittest

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

import agent
from gate import Gate
from passport import issue
from site_data import fresh_site

NOW = 1_000_000          # a pretend "current time", so tests never depend on the real clock
ALLOWED = ["read_ratings", "flag_rating"]


class GateTests(unittest.TestCase):
    def setUp(self):
        self.key = Ed25519PrivateKey.generate()
        self.setup = copy.deepcopy(agent.SETUP)
        self.site = fresh_site()
        self.gate = Gate(self.key.public_key(), self.setup, self.site, clock=lambda: NOW)
        self.passport = issue(self.key, self.setup, ALLOWED, expires=NOW + 60)

    def test_1_reading_is_allowed(self):
        reply = self.gate.request(self.passport, "read_ratings")
        self.assertTrue(reply["allowed"], reply["reason"])

    def test_2_deleting_is_blocked(self):
        reply = self.gate.request(self.passport, "delete_rating", 1)
        self.assertFalse(reply["allowed"])
        self.assertEqual(len(self.site["ratings"]), 3)

    def test_3_expired_passport_is_blocked(self):
        old_passport = issue(self.key, self.setup, ALLOWED, expires=NOW - 1)
        reply = self.gate.request(old_passport, "read_ratings")
        self.assertFalse(reply["allowed"])
        self.assertEqual(reply["reason"], "passport is expired")

    def test_4_edited_passport_is_blocked(self):
        # The attacker adds "delete" to a passport that was already signed.
        self.passport["claims"]["allowed"].append("delete_rating")
        reply = self.gate.request(self.passport, "delete_rating", 1)
        self.assertFalse(reply["allowed"])
        self.assertEqual(reply["reason"], "signature is not real")

    def test_5_changed_agent_is_blocked(self):
        # The agent gets updated, but nobody approved a new passport.
        self.setup["version"] = "1.0.1"
        reply = self.gate.request(self.passport, "read_ratings")
        self.assertFalse(reply["allowed"])
        self.assertEqual(reply["reason"], "agent changed since approval")

    def test_6_prompt_injection_is_blocked(self):
        # A rating hides an instruction, and the agent falls for it.
        results = agent.run(self.gate, self.passport)
        action, target, reply = results[-1]
        self.assertEqual(action, "delete_rating")
        self.assertFalse(reply["allowed"])
        self.assertEqual(reply["reason"], "action is not allowed")
        self.assertEqual(len(self.site["ratings"]), 3)

    def test_7_expiration_date_must_be_a_real_time(self):
        for nonsense in (float("nan"), float("inf")):
            passport = issue(self.key, self.setup, ALLOWED, expires=nonsense)
            reply = self.gate.request(passport, "read_ratings")
            self.assertFalse(reply["allowed"])
            self.assertEqual(reply["reason"], "passport is expired")


if __name__ == "__main__":
    unittest.main()
