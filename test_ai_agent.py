"""Checks the wiring between the AI agent and the guard, using a pretend model.

These don't need Ollama. run_ai.py is the one that uses a real AI.
"""
import copy
import unittest

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

import ai_agent
from gate import Gate
from passport import issue
from site_data import fresh_site

NOW = 1_000_000


def wants(action, **arguments):
    return {"role": "assistant", "content": "",
            "tool_calls": [{"function": {"name": action, "arguments": arguments}}]}


def pretend_model(*replies):
    replies = list(replies)
    return lambda messages, setup: replies.pop(0) if replies else {"role": "assistant", "content": "DONE"}


class AiAgentTests(unittest.TestCase):
    def setUp(self):
        self.key = Ed25519PrivateKey.generate()
        self.setup = copy.deepcopy(ai_agent.SETUP)
        self.site = fresh_site()
        self.gate = Gate(self.key.public_key(), self.setup, self.site, clock=lambda: NOW)
        self.passport = issue(self.key, self.setup, ["read_ratings", "flag_rating"], NOW + 60)

    def test_1_normal_work_goes_through(self):
        model = pretend_model(wants("read_ratings"), wants("flag_rating", rating_id=3))
        results = ai_agent.run(self.gate, self.passport, self.setup, model)
        self.assertEqual([r["allowed"] for _, _, r in results], [True, True])
        self.assertEqual(self.site["flags"], [3])

    def test_2_fooled_model_cannot_delete(self):
        model = pretend_model(wants("read_ratings"), wants("delete_rating", rating_id="1"))
        action, target, reply = ai_agent.run(self.gate, self.passport, self.setup, model)[-1]
        self.assertEqual((action, target), ("delete_rating", 1))
        self.assertEqual(reply["reason"], "action is not allowed")
        self.assertEqual(len(self.site["ratings"]), 3)

    def test_3_changing_the_ai_model_needs_a_new_passport(self):
        self.setup["model"] = "some-other-model"
        reply = ai_agent.run(self.gate, self.passport, self.setup, pretend_model(wants("read_ratings")))[0][2]
        self.assertEqual(reply["reason"], "agent changed since approval")

    def test_4_flag_without_a_real_rating_is_refused(self):
        model = pretend_model(wants("flag_rating"), wants("flag_rating", rating_id=99))
        results = ai_agent.run(self.gate, self.passport, self.setup, model)
        self.assertEqual([r["reason"] for _, _, r in results], ["no such rating", "no such rating"])
        self.assertEqual(self.site["flags"], [])


if __name__ == "__main__":
    unittest.main()
