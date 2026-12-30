#!/usr/bin/env python3
"""R12 source-boundary regressions: synthetic HTTP, no live data or broker calls."""
import csv
import io
import tempfile
import unittest
from email.message import Message
from pathlib import Path
from unittest import mock
from urllib.request import HTTPSHandler
from urllib.response import addinfourl
import urllib.request
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.mira_data import net, storage, emit, technical, screening
from tools.mira_data.adapters import yahoo_chart
from tools.mira_data.canonical import CanonicalRecord, POSTURES

BLOCKED = (
    "https://query1.finance.yahoo.com/v8/finance/chart/TEST",
    "https://finance.yahoo.com./quote/TEST",
    "https://finance.yahoo.co.jp/quote/TEST",
    "https://uk.finance.yahoo.co.uk/quote/TEST",
    "https://stockanalysis.com/stocks/test/history",
    "https://www.macrotrends.net/stocks/test",
    "https://finviz.com/quote.ashx?t=TEST",
    "https://stooq.com/q/d/l/?s=test",
    "https://www.google.com/finance/quote/TEST",
    "https://www.google.co.jp/FINANCE/quote/TEST",
    "https://www.google.com.hk/intl/zh-HK/finance/quote/TEST",
    "https://google.co.uk/%66inance/quote/TEST",
    "https://google.de/foo/../finance/quote/TEST",
    "https://finance.google.com/",
    "https://www.google.com/finance;foo",
    "https://www.google.com/finance%3Fquote",
    "https://www.google.com/%2ffinance",
    "https://www.google.com/%2566inance",
)
ALLOWED = (
    "https://data.sec.gov/mock.json",
    "https://api.bls.gov/publicAPI/v2/timeseries/data/TEST",
    "https://google.co.jp/search?q=finance",
    "https://www.google.com/maps",
    "https://www.google.com/finance-news",
    "https://yahoo.com.example.test/finance",
    "https://notyahoo.com/finance",
    "https://yahoo.co.jp.example.test/finance",
)
REDIRECT_TARGETS = (
    "https://query1.finance.yahoo.com/v8/finance/chart/TEST",
    "//finance.google.co.jp/",
    "https://www.google.com.tw/%66inance/quote/TEST",
    "https://www.google.com/intl/zh/finance",
)

class SyntheticNetwork:
    def __init__(self, redirects=None):
        self.visited = []
        self.redirects = redirects or {}
        self.real_build = urllib.request.build_opener

    def opener(self, *handlers):
        owner = self

        class FakeHTTPS(HTTPSHandler):
            def https_open(self, req):
                url = req.full_url
                owner.visited.append(url)
                headers = Message()
                next_url = owner.redirects.get(url)
                if next_url:
                    headers["Location"] = next_url
                    response = addinfourl(io.BytesIO(b""), headers, url, 302)
                    response.msg = "Found"
                else:
                    headers["Content-Type"] = "application/json"
                    response = addinfourl(io.BytesIO(b'{"ok":true}'), headers, url, 200)
                    response.msg = "OK"
                return response

        return self.real_build(FakeHTTPS(), *handlers)

    def __enter__(self):
        self.build_patch = mock.patch.object(net.urllib.request, "build_opener", side_effect=self.opener)
        self.urlopen_patch = mock.patch.object(net.urllib.request, "urlopen",
            side_effect=lambda req, timeout=None: self.opener().open(req, timeout=timeout))
        self.build_patch.start()
        self.urlopen_patch.start()
        return self

    def __exit__(self, *args):
        self.urlopen_patch.stop()
        self.build_patch.stop()


def fake_record(source="ibkr_gateway"):
    return CanonicalRecord(family="market_price", research_object="SYNTH", market_scope="US",
        metric="last_close", value=1, unit="USD", currency="USD", period="2026-07-01",
        period_type="point_in_time", as_of_date="2026-07-01", source_date="2026-07-01",
        posture=POSTURES[source], url_or_path="mock://synthetic")


class SourceRights(unittest.TestCase):
    def test_direct_blocked_before_transport(self):
        for target in BLOCKED:
            with self.subTest(target=target), SyntheticNetwork() as traffic:
                with self.assertRaises(net.FetchError):
                    net.get_json(target, retries=0)
                self.assertEqual(traffic.visited, [])

    def test_unrelated_hosts_and_google_paths_remain_available(self):
        for target in ALLOWED:
            with self.subTest(target=target), SyntheticNetwork() as traffic:
                self.assertEqual(net.get_json(target, retries=0), {"ok": True})
                self.assertEqual(traffic.visited, [target])

    def test_redirect_denied_before_second_request(self):
        origin = "https://data.sec.gov/redirect.json"
        for target in REDIRECT_TARGETS:
            with self.subTest(target=target), SyntheticNetwork({origin: target}) as traffic:
                with self.assertRaises(net.FetchError):
                    net.get_json(origin, retries=0)
                self.assertEqual(traffic.visited, [origin])

    def test_relative_google_finance_redirect_rejected(self):
        origin = "https://www.google.co.jp/start"
        with SyntheticNetwork({origin: "/finance/quote/TEST"}) as traffic:
            with self.assertRaises(net.FetchError):
                net.get_json(origin, retries=0)
            self.assertEqual(traffic.visited, [origin])

    def test_allowed_redirect_preserves_read_only_transport(self):
        origin = "https://data.sec.gov/redirect.json"
        target = "https://data.sec.gov/document.json"
        with SyntheticNetwork({origin: "/document.json"}) as traffic:
            self.assertEqual(net.get_json(origin, retries=0), {"ok": True})
            self.assertEqual(traffic.visited, [origin, target])

    def test_production_routes_no_transport_on_blocked_source(self):
        with mock.patch.object(technical, "_default_market_provider", return_value=""):
            routes = (lambda: yahoo_chart.fetch_market_price("TEST", as_of="2026-07-01"),
                      lambda: technical._fetch_technical_price("TEST", as_of="2026-07-01"),
                      lambda: screening._last_close("TEST", as_of="2026-07-01"))
            for fetch in routes:
                with self.subTest(route=fetch), SyntheticNetwork() as traffic:
                    with self.assertRaises(net.FetchError):
                        fetch()
                    self.assertEqual(traffic.visited, [])

    def test_screening_keeps_sec_only_without_missing_price_attribution(self):
        obs = {
            "long_term_debt":[{"_span":None, "end":"2026-06-30", "val":10}],
            "stockholders_equity":[{"_span":None, "end":"2026-06-30", "val":20}],
        }
        with (mock.patch.object(screening.scf, "load_facts", return_value=("SYNTH",{},"mock://sec")),
              mock.patch.object(screening.scf, "metric_observations", side_effect=lambda f,m,**kw:obs.get(m,[])),
              mock.patch.object(screening,"_last_close",side_effect=net.FetchError("synthetic missing licensed price")) as price):
            row, recs = screening._screen_one("SYNTH","TEST",{"max_debt_to_equity":1.0},"2026-07-01","US")
            self.assertEqual(row["screen_status"],"pass")
            self.assertEqual(row["debt_to_equity"],0.5)
            self.assertEqual(row["market_cap_usd"],"source_gap")
            self.assertEqual(row["fcf_yield"],"source_gap")
            self.assertEqual(row["upstream_sources"],"sec_companyfacts_api:SYNTH")
            self.assertTrue(recs)
            self.assertTrue(all(r.upstream_sources=="sec_companyfacts_api:SYNTH" for r in recs))
            price.assert_not_called()
            row, recs = screening._screen_one("SYNTH","TEST",{"min_market_cap":1},"2026-07-01","US")
            self.assertEqual(row["screen_status"],"data_gap")
            self.assertEqual(recs,[])

    def test_root_symlink_rejects_actual_private_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"public").mkdir()
            (root/"private").symlink_to(root/"public", target_is_directory=True)
            with mock.patch.object(storage, "REPO_ROOT", root):
                with self.assertRaises(net.FetchError):
                    emit.emit_bundle([fake_record()], out_dir=str(root/"private"/"report"),
                        research_object="SYNTH", market_scope="US", endpoint="mock://synthetic")
            self.assertEqual(list((root/"public").iterdir()), [])

    def test_normal_private_path_still_works(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch.object(storage, "REPO_ROOT", root):
                res = emit.emit_bundle([fake_record()], out_dir=str(root/"private"/"report"),
                    research_object="SYNTH", market_scope="US", endpoint="mock://synthetic")
                self.assertTrue(Path(res["manifest"]).is_file())

    def test_yahoo_raw_fixture_not_persistable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch.object(storage, "REPO_ROOT", root):
                with self.assertRaises(net.FetchError):
                    emit.emit_bundle([fake_record("yahoo_chart")], out_dir=str(root/"private"/"report"),
                        research_object="SYNTH", market_scope="US", endpoint="mock://synthetic")
            self.assertFalse((root/"private").exists())

    def test_restricted_registry_entries_not_automated(self):
        with (ROOT/"data"/"source-registry.csv").open(encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        restricted = [r for r in rows if r["source_id"].startswith(
            ("yahoo_", "stockanalysis_", "macrotrends_", "finviz_", "stooq_"))]
        self.assertGreaterEqual(len(restricted), 19)
        for row in restricted:
            with self.subTest(row=row["source_id"]):
                self.assertEqual(row["acquisition_mode"], "manual")
                self.assertEqual(row["access_method"], "manual_attach")
                self.assertIn("R12", row["notes"])

if __name__ == "__main__":
    unittest.main(verbosity=2)
