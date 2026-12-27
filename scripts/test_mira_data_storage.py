#!/usr/bin/env python3
"""Private storage boundary regression, with fake metrics only and no broker connection."""
import csv,json,sys,tempfile,unittest
from pathlib import Path
from unittest import mock
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.mira_data import emit,net,screening,technical, __main__ as cli
from tools.mira_data.validate import validate_bundle
from tools.mira_data.canonical import CanonicalRecord,POSTURES
from tools.mira_data.adapters import ibkr_gateway

def record(source,metric,derived=False,upstream=""):
    return CanonicalRecord(family="market_price" if source!="sec_companyfacts" else "company_financials",
        research_object="SYNTH",market_scope="US",metric=metric,value=1,
        unit="ratio",period="2026-07-01",period_type="point_in_time",
        as_of_date="2026-07-01",source_date="2026-07-01",posture=POSTURES[source],
        url_or_path="mock://synthetic",derived=derived,upstream_sources=upstream)

class StorageContract(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        # Once implemented, storage policy can be tested without a real checkout.
        self.patch=mock.patch("tools.mira_data.storage.REPO_ROOT",self.root)
        try:self.patch.start()
        except (ModuleNotFoundError,AttributeError):pass
        else:self.addCleanup(self.patch.stop)

    def write(self,records,out):
        return emit.emit_bundle(records,out_dir=str(out),research_object="SYNTH",
            market_scope="US",endpoint="mock://synthetic")

    def test_mixed_private_source_blocks_before_public_write(self):
        public=self.root/"public"
        with self.assertRaises(net.FetchError):
            self.write([record("sec_companyfacts","public"),record("ibkr_gateway","private")],public)
        self.assertFalse(public.exists())

    def test_derivation_inherits_restricted_upstream(self):
        public=self.root/"public"
        r=record("sec_companyfacts","mixed",True,"sec_companyfacts_api:SYNTH;yahoo_chart_api_v8:SYNTH")
        with self.assertRaises(net.FetchError):
            self.write([r],public)
        self.assertFalse(public.exists())
        out=self.root/"private"/"mixed"
        self.write([r],out)
        m=json.loads((out/"dataset-manifest.json").read_text())
        self.assertEqual(m["storage_scope"],"private")
        self.assertEqual(m["redistribution_allowed"],"unknown")
        self.assertEqual(set(m["upstream_source_ids"]),{"sec_companyfacts_api","yahoo_chart_api_v8"})
        self.assertFalse(any(x.level=="ERROR" for x in validate_bundle(str(out))))

    def test_per_record_policy_correct_speaker(self):
        out=self.root/"private"/"mixed"
        self.write([record("sec_companyfacts","pub"),record("futu_opend","pri")],out)
        m=json.loads((out/"dataset-manifest.json").read_text())
        self.assertEqual(m["storage_scope"],"private")
        self.assertEqual(m["redistribution_allowed"],"no")
        with (out/"evidence-log.csv").open() as f:
            rows=list(csv.DictReader(f))
        self.assertEqual([r["source_speaker"] for r in rows],["issuer","broker_gateway"])

    def test_pure_public_remains_usable(self):
        public=self.root/"public"
        self.write([record("sec_companyfacts","public")],public)
        self.assertEqual(json.loads((public/"dataset-manifest.json").read_text())["storage_scope"],"tracked_allowed")

    def test_symlink_escape_blocks(self):
        (self.root/"private").mkdir()
        dest=self.root/"elsewhere";dest.mkdir()
        (self.root/"private"/"escape").symlink_to(dest,target_is_directory=True)
        with self.assertRaises(net.FetchError):
            self.write([record("yahoo_chart","raw")],self.root/"private"/"escape")
        self.assertEqual(list(dest.iterdir()),[])

    def test_private_file_symlink_cannot_escape(self):
        out=self.root/"private"/"data";out.mkdir(parents=True)
        external=self.root/"external.csv";external.write_text("UNCHANGED")
        (out/"evidence-log.csv").symlink_to(external)
        with self.assertRaises(net.FetchError):
            self.write([record("ibkr_gateway","private")],out)
        self.assertEqual(external.read_text(),"UNCHANGED")
        self.assertFalse((out/"dataset-manifest.json").exists())

    def test_series_name_cannot_traverse(self):
        out=self.root/"private"/"data"
        with self.assertRaises(net.FetchError):
            emit.emit_bundle([record("ibkr_gateway","private")],out_dir=str(out),
                research_object="SYNTH",market_scope="US",endpoint="mock://synthetic",
                series={"name":"../../escape","columns":["x"],"rows":[{"x":1}]})
        self.assertFalse((self.root/"escape.csv").exists())

    def test_invalid_private_position_output_does_not_connect(self):
        # Mock would return nonsense, so an unintended connection is detectable;
        # never invokes a real broker.
        with mock.patch.object(ibkr_gateway,"_connect") as connect:
            with self.assertRaises(net.FetchError):
                ibkr_gateway.emit_position_snapshot(str(self.root/"public"))
            connect.assert_not_called()

    def test_cli_rejects_unsafe_output_before_fetch(self):
        out=str(self.root/"public")
        with mock.patch.object(cli,"_effective_fetch_family",return_value="market_price"), \
             mock.patch.dict(cli.FETCHERS,{"market_price":("mock",mock.Mock(),"mock://x")}):
            self.assertEqual(cli.main(["fetch","market_price","TEST","--out",out]),2)
            cli.FETCHERS["market_price"][1].assert_not_called()
        with mock.patch.object(technical,"compute_technical") as fetch:
            self.assertEqual(cli.main(["technical","TEST","--out",out]),2)
            fetch.assert_not_called()

    def test_screen_and_technical_emit_directly_in_private_only(self):
        with self.assertRaises(net.FetchError):
            screening.emit_watchlist_rows(str(self.root/"public"),[])
        with self.assertRaises(net.FetchError):
            technical.emit_check_row(str(self.root/"public"),{})
        self.assertFalse((self.root/"public").exists())

if __name__=="__main__":unittest.main(verbosity=2)
