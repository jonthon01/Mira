#!/usr/bin/env python3
"""Temporal and malformed-payload invariants; no external network."""
from __future__ import annotations
import datetime as dt
import sys
import unittest
from pathlib import Path
from unittest import mock
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.mira_data import fundamentals, net, screening, technical
from tools.mira_data.adapters import sec_companyfacts as scf, yahoo_chart, bls

CUTOFF = "2026-04-01"
TAG = "RevenueFromContractWithCustomerExcludingAssessedTax"

def fact(end, filed, val, fy, start):
    return dict(end=end, filed=filed, val=val, fy=fy, fp="Q1", start=start)

def facts():
    return {"us-gaap": {TAG: {"units": {"USD": [
        fact("2025-03-31", "2025-05-01", 100, 2025, "2025-01-01"),
        fact("2025-12-31", "2026-02-10", 160, 2025, "2025-10-01"),
        fact("2026-03-31", "2026-05-10", 900, 2026, "2026-01-01"),
    ]}}}}

def yahoo_payload():
    dates = ["2026-03-30", "2026-03-31", "2026-04-02"]
    stamps = [int(dt.datetime.fromisoformat(x).replace(tzinfo=dt.timezone.utc).timestamp()) for x in dates]
    return {"chart": {"result": [{"meta": {"currency": "USD", "regularMarketPrice": 999,
            "regularMarketVolume": 999, "fiftyTwoWeekHigh": 999, "fiftyTwoWeekLow": 1},
            "timestamp": stamps, "indicators": {"quote": [
            {"open":[10,12,999], "high":[11,13,1000], "low":[9,11,998],
             "close":[10,12,999], "volume":[100,120,999]}]}}]}}

class CutoffContract(unittest.TestCase):
    def test_snapshot_excludes_future_filing(self):
        with mock.patch.object(scf, "load_facts", return_value=("0000000001", facts(), "https://example.test")):
            res = scf.fetch_company_financials("TEST", as_of=CUTOFF)
        record = next(r for r in res.records if r.metric == "revenue")
        self.assertEqual(record.value, 160)
        self.assertEqual(record.source_date, "2026-02-10")

    def test_observations_exclude_unknown_and_future(self):
        f=facts()
        del f["us-gaap"][TAG]["units"]["USD"][0]["filed"]
        res = scf.metric_observations(f, "revenue", as_of=CUTOFF)
        self.assertEqual([o["val"] for o in res], [160])

    def test_tag_selection_cannot_use_future_tag(self):
        f=facts()
        f["us-gaap"]["Revenues"]={"units":{"USD":[fact("2026-06-30","2026-08-01",777,2026,"2026-04-01")]}}
        with mock.patch.object(scf, "load_facts", return_value=("0000000001",f,"https://example.test")):
            res=scf.fetch_company_financials("TEST",as_of=CUTOFF)
        self.assertEqual(res.records[0].value,160)

    def test_no_available_historical_fact_is_gap(self):
        with (mock.patch.object(scf,"load_facts",return_value=("0000000001",facts(),"https://example.test")),
              self.assertRaises(net.FetchError)):
            scf.fetch_company_financials("TEST",as_of="2020-01-01")

    def test_malformed_compact_rows_dont_break_parser(self):
        payload={"fields":["cik","ticker"],"data":[[320193,"AAPL"],None,42,[],{"x":1,"y":2},
                   ["-3","NEG"],["0","ZERO"],[3.7,"FRAC"],[123,None],[123,[]],[123,{}]]}
        self.assertEqual(scf._parse_ticker_cik_map(payload),{"AAPL":"0000320193"})

    def test_future_period_not_fresh(self):
        self.assertFalse(screening._fresh({"end":"2026-04-02"},CUTOFF))

    def test_yahoo_cutoff_uses_bars_not_current_metadata(self):
        r=yahoo_chart.normalize_chart_payload(yahoo_payload(),"TEST",as_of=CUTOFF,range_="1y")
        self.assertEqual([v["date"] for v in r.series["rows"]],["2026-03-30","2026-03-31"])
        metrics={v.metric:v for v in r.records}
        self.assertEqual(metrics["last_close"].value,12)
        self.assertEqual(metrics["last_volume"].value,120)
        self.assertNotIn("fifty_two_week_high",metrics)
        self.assertTrue(all(v.source_date<=CUTOFF for v in r.records))

    def test_technical_forward_cutoff_and_no_future_bars(self):
        fixture=yahoo_chart.normalize_chart_payload(yahoo_payload(),"TEST",as_of=CUTOFF)
        with mock.patch.object(technical,"_fetch_technical_price",return_value=fixture):
            r=technical.compute_technical("TEST",as_of=CUTOFF)
        self.assertEqual(r.summary["close_price"],12)

    def test_screening_last_close_uses_cutoff(self):
        fixture=yahoo_chart.normalize_chart_payload(yahoo_payload(),"TEST",as_of=CUTOFF)
        price, date=screening._select_last_close(fixture)
        self.assertEqual((price,date),(12,"2026-03-31"))

    def test_technical_missing_ticker_is_gap_and_missing_benchmark_is_unknown(self):
        with mock.patch.object(technical, "_fetch_technical_price", return_value=mock.Mock(series={"rows":[]})):
            with self.assertRaises(net.FetchError):
                technical.compute_technical("TEST",as_of=CUTOFF)
        with mock.patch.object(technical, "_fetch_technical_price", side_effect=net.FetchError("gap")):
            self.assertTrue(all(v is None for v in technical._benchmark_returns("SPY",as_of=CUTOFF).values()))

    def test_bls_no_fake_historical_vintage(self):
        with mock.patch.object(bls.net,"get_json") as fetch:
            with self.assertRaises(net.FetchError):
                bls.fetch_macro_series("TEST",as_of=CUTOFF)
            fetch.assert_not_called()

    def test_bls_identity_and_missing_latest_value(self):
        def payload(series_id,value):
            return {"status":"REQUEST_SUCCEEDED","Results":{"series":[{"seriesID":series_id,
                "data":[{"year":"2026","period":"M11","periodName":"November","value":value}]}]}}
        for data in (payload("OTHER","100"),payload("TEST","-"),payload("TEST","NaN")):
            with mock.patch.object(bls.net,"get_json",return_value=data):
                with self.assertRaises(net.FetchError):bls.fetch_macro_series("TEST")
        with mock.patch.object(bls.net,"get_json",return_value=payload("TEST","100")):
            result=bls.fetch_macro_series("TEST")
        self.assertEqual(result.records[0].value,100.0)
        self.assertIn("retrieval",result.records[0].provenance["source_date_basis"])

    def test_fundamental_deltas_exclude_future_filing(self):
        f=facts()
        f["us-gaap"][TAG]["units"]["USD"]=[
            fact("2024-03-31","2024-05-01",80,2024,"2024-01-01"),
            fact("2025-03-31","2025-05-01",100,2025,"2025-01-01"),
            fact("2026-03-31","2026-05-10",900,2026,"2026-01-01")]
        with mock.patch.object(scf,"load_facts",return_value=("0000000001",f,"https://example.test")):
            result=fundamentals.compute_deltas("TEST",as_of=CUTOFF)
        self.assertEqual(next(r.value for r in result if r.metric=="revenue_yoy"),0.25)

if __name__=="__main__":
    unittest.main(verbosity=2)
