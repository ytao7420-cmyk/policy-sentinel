from __future__ import annotations

import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACT_PATH = ROOT / "contracts" / "policy_sentinel.py"
SOURCE = CONTRACT_PATH.read_text(encoding="utf-8")

sys.modules.pop("genlayer", None)
sys.modules["genlayer"] = importlib.import_module("fake_genlayer")
from fake_genlayer import gl, reset_stub  # noqa: E402

spec = importlib.util.spec_from_file_location("policy_sentinel", CONTRACT_PATH)
module = importlib.util.module_from_spec(spec)
sys.modules["policy_sentinel"] = module
assert spec.loader is not None
spec.loader.exec_module(module)
PolicySentinel = module.PolicySentinel
normalize_decision = module.normalize_decision
CONSENSUS_PRINCIPLE = module.CONSENSUS_PRINCIPLE

ROBOTS = "https://www.python.org/robots.txt"
PERMITTED_ACTION = (
    "A generic crawler using User-agent: * may fetch https://www.python.org/downloads/, "
    "a path not listed under Disallow for User-agent: *."
)
PROHIBITED_ACTION = (
    "The HTTrack crawler may fetch any path on python.org, including the site root, "
    "even though this robots.txt file lists Disallow: / for the HTTrack user-agent."
)


def decision_json(verdict: str, **fields: str) -> str:
    payload = {
        "verdict": verdict,
        "source_quote": fields.get("source_quote", "User-agent: HTTrack\nDisallow: /"),
        "rationale": fields.get("rationale", "The fetched text supports this verdict."),
    }
    return json.dumps(payload)


def open_standard_case(contract: PolicySentinel, url=ROBOTS, action=PROHIBITED_ACTION) -> str:
    before = int(contract.case_count())
    contract.open_case(url, action)
    return "ps-" + str(before + 1)


class PolicySentinelTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_stub()
        gl.nondet.web.pages = {
            ROBOTS: "User-agent: HTTrack\nDisallow: /\nUser-agent: *\nDisallow: /webstats/\n",
        }
        self.contract = PolicySentinel()
        self.contract.__init__()

    def test_open_case_is_open_with_empty_verdict(self) -> None:
        case_id = open_standard_case(self.contract)
        record = self.contract.get_case(case_id)
        self.assertEqual(record["status"], "OPEN")
        self.assertEqual(record["verdict"], "")
        self.assertEqual(record["policy_url"], ROBOTS)
        self.assertEqual(list(self.contract.list_case_ids()), [case_id])
        self.assertEqual(int(self.contract.case_count()), 1)

    def test_rejects_non_https_and_short_action(self) -> None:
        with self.assertRaises(Exception):
            self.contract.open_case("http://www.python.org/robots.txt", PROHIBITED_ACTION)
        with self.assertRaises(Exception):
            self.contract.open_case("javascript:alert(1)", PROHIBITED_ACTION)
        with self.assertRaises(Exception):
            self.contract.open_case(ROBOTS, "short")
        self.assertEqual(int(self.contract.case_count()), 0)

    def test_adjudicate_stores_consensus_result(self) -> None:
        case_id = open_standard_case(self.contract)
        gl.nondet.next_prompt_result = decision_json("PROHIBITED")
        self.contract.adjudicate(case_id)
        record = self.contract.get_case(case_id)
        self.assertEqual(record["status"], "SETTLED")
        self.assertEqual(record["verdict"], "PROHIBITED")
        self.assertIn("fetched text", record["rationale"])
        self.assertEqual(record["consensus_principle"], CONSENSUS_PRINCIPLE)
        self.assertIs(gl.eq_principle.last_fn is not None, True)
        self.assertEqual(gl.eq_principle.last_principle, CONSENSUS_PRINCIPLE)
        self.assertEqual(len(gl.nondet.prompts), 1)
        self.assertIn(ROBOTS, gl.nondet.prompts[0])
        self.assertIn(PROHIBITED_ACTION, gl.nondet.prompts[0])

    def test_verdict_comes_from_consensus_not_url_or_keywords(self) -> None:
        """A robots.txt page with Disallow still stores PERMITTED if consensus says so."""
        case_id = open_standard_case(self.contract)
        gl.nondet.next_prompt_result = decision_json(
            "PERMITTED",
            rationale="The leader and validators agreed the fetched text allows the action.",
        )
        self.contract.adjudicate(case_id)
        record = self.contract.get_case(case_id)
        self.assertEqual(record["verdict"], "PERMITTED")
        self.assertNotIn("lookup", record["rationale"].lower())

    def test_ambiguous_when_fetch_fails_and_consensus_says_so(self) -> None:
        case_id = open_standard_case(self.contract, url="https://example.com/not-a-policy")
        gl.nondet.web.fail_urls.add("https://example.com/not-a-policy")
        gl.nondet.next_prompt_result = decision_json(
            "AMBIGUOUS",
            source_quote="",
            rationale="The policy source could not be read, so the text is insufficient.",
        )
        self.contract.adjudicate(case_id)
        self.assertEqual(self.contract.get_settlement(case_id)["verdict"], "AMBIGUOUS")
        self.assertIn("[FETCH_FAILED]", gl.nondet.prompts[0])

    def test_cannot_adjudicate_twice_or_unknown(self) -> None:
        case_id = open_standard_case(self.contract)
        gl.nondet.next_prompt_result = decision_json("PROHIBITED")
        self.contract.adjudicate(case_id)
        with self.assertRaises(Exception):
            self.contract.adjudicate(case_id)
        with self.assertRaises(Exception):
            self.contract.adjudicate("ps-missing")

    def test_normalize_decision_accepts_fenced_json(self) -> None:
        raw = """```json
        {"verdict": "permitted", "source_quote": "a", "rationale": "c"}
        ```"""
        self.assertEqual(normalize_decision(raw)["verdict"], "PERMITTED")
        with self.assertRaises(Exception):
            normalize_decision({"verdict": "YES"})

    def test_source_uses_comparative_web_consensus(self) -> None:
        self.assertIn("gl.eq_principle.prompt_comparative", SOURCE)
        self.assertIn("gl.nondet.web.render", SOURCE)
        self.assertIn("gl.nondet.exec_prompt", SOURCE)
        self.assertNotIn("prompt_non_comparative", SOURCE)
        lowered = SOURCE.lower()
        self.assertNotIn("policy_matrix", lowered)
        self.assertNotIn("hostname_table", lowered)
        assign_block = SOURCE.split("def adjudicate")[1]
        self.assertIn('stored.verdict = decision["verdict"]', assign_block)
        self.assertNotIn("PERMITTED if", assign_block.split("def evaluate")[0])


if __name__ == "__main__":
    unittest.main()
