"""Deterministic regression tests for scheduled-report envelopes."""
import copy
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.mira_data.report_evidence_contract import validate_file, validate_report_evidence

PRODUCER = "synthetic-producer"
VERSION = "a" * 64
AS_OF = "2026-12-31T22:00:00Z"
SCHEMA = "mira.us.r9"
REQUIRED = ("source_posture", "as_of", "market_session", "source_names",
            "freshness", "stale_after", "must_refresh_if")

def seal(p):
    return {"payload": p, "sha256": hashlib.sha256(json.dumps(
        p, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        allow_nan=False).encode("utf-8")).hexdigest()}

def base():
    return dict(schema=SCHEMA, producer_id=PRODUCER, contextVersion=VERSION,
                as_of=AS_OF, source_posture="B: official facts only",
                market_session="regular closed", source_names=["official"],
                freshness="verified daily", stale_after="2027-01-01T13:00:00Z",
                must_refresh_if=["next session"], hard_gate="BLOCKED",
                quality_gate="Unknown", can_publish=False, grade="B")

class ContractTests(unittest.TestCase):
    def check(self, d, **kwargs):
        expected = dict(expected_schema=SCHEMA, expected_producer_id=PRODUCER,
                        expected_context_version=VERSION, expected_as_of=AS_OF)
        expected.update(kwargs)
        return validate_report_evidence(d, **expected)

    def assertRejected(self, p, **kw):
        self.assertTrue(self.check(seal(p), **kw))

    def test_good(self):
        self.assertEqual(self.check(seal(base())), ())

    def test_history_replay_missing_six_and_five(self):
        for kept in [("market_session",), ("source_posture", "market_session")]:
            with self.subTest(kept=kept):
                p = base()
                for k in REQUIRED:
                    if k not in kept:
                        del p[k]
                issues = self.check(seal(p))
                for k in REQUIRED:
                    if k not in kept:
                        self.assertTrue(any(k in x for x in issues), k)

    def test_every_required_field(self):
        for k in REQUIRED:
            with self.subTest(field=k):
                p=base(); del p[k]; self.assertRejected(p)

    def test_empty_and_wrong_type(self):
        for k in REQUIRED:
            for val in [None, "", "  ", [], {}, True, 1]:
                with self.subTest(field=k, val=val):
                    p=base(); p[k]=val; self.assertRejected(p)

    def test_array_entries(self):
        for k in ("source_names", "must_refresh_if"):
            for val in [[""], ["  "], [3], ["valid", None]]:
                p=base(); p[k]=val; self.assertRejected(p)

    def test_invalid_or_future_time(self):
        for k,v in [("as_of","2026-12-31"),("as_of","2026-12-31T22:00:00"),
                    ("as_of","2026-12-31T22:01:00Z"),
                    ("as_of","2026-12-31T22:00:00.0000001Z"),
                    ("as_of","2026-12-31T23:00:00+00:60"),
                    ("stale_after",AS_OF),("stale_after","2026-12-30T22:00:00Z"),
                    ("stale_after","2027-01-01")]:
            p=base(); p[k]=v; self.assertRejected(p)
        p=base(); p["as_of"]="2026-12-31T17:00:00-05:00"
        self.assertEqual(self.check(seal(p)), ())

    def test_identity_aliases_and_schema(self):
        for k,v in [("producer_id","wrong"),("contextVersion","b"*64),
                    ("contextVersion","a"*63),("schema","bogus"),
                    ("automation_id","wrong"),("context_version","b"*64)]:
            p=base(); p[k]=v; self.assertRejected(p)
        p=base(); p.update(automation_id=PRODUCER,context_version=VERSION)
        self.assertEqual(self.check(seal(p)),())

    def test_hash_tamper_and_wrapper(self):
        d=seal(base()); d["payload"]["freshness"]="tampered"; self.assertTrue(self.check(d))
        for d in [None,[],{},{"payload":base()}, {"sha256":"a"*64,"payload":[]},
                  {"sha256":"A"*64,"payload":base()}]:
            self.assertTrue(self.check(d))

    def test_blocked_gate_never_promotes(self):
        for changes in [{"can_publish":True},{"grade":"A"},{"market_grade":"A"},
                        {"hard_gate":"PASS","quality_gate":"PASS","can_publish":True},
                        {"can_publish":"false"},{"hard_gate":None},{"quality_gate":None}]:
            p=base(); p.update(changes); self.assertRejected(p)
        p=base(); p.update(hard_gate="PASS",quality_gate="PASS",can_publish=True,grade="A")
        self.assertRejected(p)
        self.assertEqual(self.check(seal(p), publication_authorized=True),())
        del p["grade"]; self.assertRejected(p,publication_authorized=True)
        p["grade"]="A"; p["quality_gate"]="Unknown"; self.assertRejected(p,publication_authorized=True)

    def test_daily_grade_without_can_publish(self):
        p=base(); p["schema"]="mira.daily.r13"; del p["can_publish"]; del p["grade"]
        p["market_grade"]="B"
        self.assertEqual(self.check(seal(p),expected_schema="mira.daily.r13"),())
        p["market_grade"]="A"; self.assertRejected(p,expected_schema="mira.daily.r13")

    def test_file_reject_duplicate_nonfinite_and_invalid_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"evidence.json"
            kwargs=dict(expected_schema=SCHEMA,expected_producer_id=PRODUCER,
                        expected_context_version=VERSION,expected_as_of=AS_OF)
            valid=json.dumps(seal(base()),ensure_ascii=False)
            p.write_text(valid,encoding="utf-8")
            self.assertEqual(validate_file(p,**kwargs),())
            for bad in ['{"payload":{}, "payload":{}}', '{"payload":{"v":NaN}}',
                        '{"payload":{"v":1e999}}', '[', '"\\ud800"']:
                p.write_text(bad,encoding="utf-8")
                self.assertTrue(validate_file(p,**kwargs),bad)

    def test_bad_external_expectations(self):
        for kw in [dict(expected_schema=""),dict(expected_producer_id=""),
                   dict(expected_context_version="a"*63),dict(expected_as_of="2026-12-31"),
                   dict(publication_authorized="yes")]:
            self.assertTrue(self.check(seal(base()),**kw))

if __name__ == "__main__":
    unittest.main(verbosity=2)
