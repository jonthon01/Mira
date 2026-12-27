#!/usr/bin/env python3
"""Regression tests for transient HTTP response failures."""

from __future__ import annotations

import http.client
import os
import time
from concurrent.futures import ThreadPoolExecutor
import sys
import tempfile
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.mira_data import net
from tools.mira_data.adapters import sec_companyfacts


class FakeResponse:
    def __init__(self, body_or_error, headers=None):
        self.body_or_error = body_or_error
        self.headers = headers or {}

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def read(self):
        if isinstance(self.body_or_error, Exception):
            raise self.body_or_error
        return self.body_or_error


def test_incomplete_read_retries() -> None:
    responses = [
        FakeResponse(http.client.IncompleteRead(b'{"partial":', 8)),
        FakeResponse(b'{"ok": true}'),
    ]
    with (
        mock.patch.object(net.urllib.request, "urlopen", side_effect=responses) as urlopen,
        mock.patch.object(net, "_sleep"),
    ):
        result = net.get_json("https://example.test/data", retries=1)

    assert result == {"ok": True}
    assert urlopen.call_count == 2
    print("ok incomplete response is retried")


def test_incomplete_read_exhaustion_is_fetch_error() -> None:
    responses = [
        FakeResponse(http.client.IncompleteRead(b"partial", 4)),
        FakeResponse(http.client.IncompleteRead(b"partial", 4)),
    ]
    with (
        mock.patch.object(net.urllib.request, "urlopen", side_effect=responses),
        mock.patch.object(net, "_sleep"),
    ):
        try:
            net.get("https://example.test/data", retries=1)
        except net.FetchError as exc:
            assert exc.url == "https://example.test/data"
            assert isinstance(exc.__cause__, http.client.IncompleteRead)
        else:
            raise AssertionError("expected FetchError after retry exhaustion")

    print("ok exhausted incomplete responses become FetchError")


def test_complete_json_with_missing_chunk_terminator_is_accepted() -> None:
    response = FakeResponse(
        http.client.IncompleteRead(b'{"complete": true}'),
        headers={"Content-Type": "application/json"},
    )
    with mock.patch.object(net.urllib.request, "urlopen", return_value=response) as urlopen:
        result = net.get_json("https://example.test/data.json")

    assert result == {"complete": True}
    assert urlopen.call_count == 1
    print("ok complete JSON survives a missing chunk terminator")


def test_body_decode_errors_retry_as_fetch_errors() -> None:
    responses = [
        FakeResponse(b"not-a-deflate-stream", headers={"Content-Encoding": "Deflate"}),
        FakeResponse(b'{"ok": true}'),
    ]
    with (
        mock.patch.object(net.urllib.request, "urlopen", side_effect=responses) as urlopen,
        mock.patch.object(net, "_sleep"),
    ):
        result = net.get_json("https://example.test/data", retries=1)

    assert result == {"ok": True}
    assert urlopen.call_count == 2
    print("ok body decode errors are retried")


def test_sec_ticker_map_uses_compact_exchange_payload() -> None:
    payload = {
        "fields": ["cik", "name", "ticker", "exchange"],
        "data": [[320193, "Apple Inc.", "AAPL", "Nasdaq"]],
    }
    with tempfile.TemporaryDirectory() as tmp:
        cache_path = Path(tmp) / "ticker-map.json"
        with (
            mock.patch.object(sec_companyfacts, "_require_contact"),
            mock.patch.object(sec_companyfacts, "_TICKER_CACHE_PATH", cache_path),
            mock.patch.object(sec_companyfacts.net, "get_json", return_value=payload) as get_json,
        ):
            result = sec_companyfacts.load_ticker_cik_map()
            assert cache_path.exists()

    assert result == {"AAPL": "0000320193"}
    assert get_json.call_args.args[0] == sec_companyfacts.TICKER_EXCHANGE_URL
    assert get_json.call_args.kwargs["retries"] == sec_companyfacts.SEC_MAP_RETRIES
    print("ok SEC ticker map prefers compact exchange payload")


def test_sec_ticker_map_falls_back_to_legacy_payload() -> None:
    payload = {"0": {"cik_str": 320193, "ticker": "AAPL", "title": "Apple Inc."}}
    with tempfile.TemporaryDirectory() as tmp:
        with (
            mock.patch.object(sec_companyfacts, "_require_contact"),
            mock.patch.object(sec_companyfacts, "_TICKER_CACHE_PATH", Path(tmp) / "ticker-map.json"),
            mock.patch.object(
                sec_companyfacts.net,
                "get_json",
                side_effect=[net.FetchError("truncated"), payload],
            ) as get_json,
        ):
            result = sec_companyfacts.load_ticker_cik_map()

    assert result == {"AAPL": "0000320193"}
    assert get_json.call_count == 2
    print("ok SEC ticker map falls back to legacy payload")


def test_sec_ticker_map_reuses_fresh_cache() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        cache_path = Path(tmp) / "ticker-map.json"
        cache_path.write_text('{"AAPL": "0000320193"}', encoding="utf-8")
        with (
            mock.patch.object(sec_companyfacts, "_require_contact"),
            mock.patch.object(sec_companyfacts, "_TICKER_CACHE_PATH", cache_path),
            mock.patch.object(sec_companyfacts.net, "get_json") as get_json,
        ):
            result = sec_companyfacts.load_ticker_cik_map()

    assert result == {"AAPL": "0000320193"}
    get_json.assert_not_called()
    print("ok SEC ticker map reuses fresh local cache")


def test_sec_ticker_cache_ignores_malformed_rows() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        cache_path = Path(tmp) / "ticker-map.json"
        cache_path.write_text(
            '{"AAPL": "0000320193", "BAD": "not-a-cik", "": "123"}',
            encoding="utf-8",
        )
        with (
            mock.patch.object(sec_companyfacts, "_require_contact"),
            mock.patch.object(sec_companyfacts, "_TICKER_CACHE_PATH", cache_path),
            mock.patch.object(sec_companyfacts.net, "get_json") as get_json,
        ):
            result = sec_companyfacts.load_ticker_cik_map()

    assert result == {"AAPL": "0000320193"}
    get_json.assert_not_called()
    print("ok SEC ticker cache drops malformed rows")


def test_sec_ticker_parser_ignores_non_object_payload() -> None:
    assert sec_companyfacts._parse_ticker_cik_map([]) == {}
    print("ok SEC ticker parser ignores non-object payload")


def test_sec_companyfacts_uses_bounded_retries() -> None:
    with (
        mock.patch.object(sec_companyfacts, "_require_contact"),
        mock.patch.object(
            sec_companyfacts.net,
            "get_json",
            return_value={"facts": {"us-gaap": {}}},
        ) as get_json,
    ):
        cik, facts, _ = sec_companyfacts.load_facts("AAPL", cik="0000320193")

    assert cik == "0000320193"
    assert facts == {"us-gaap": {}}
    assert get_json.call_args.kwargs["retries"] == sec_companyfacts.SEC_FACT_RETRIES
    print("ok SEC companyfacts uses bounded retries")


def test_json_non_object_or_nonfinite_is_source_gap():
    for body in (b'[]',b'null',b'{"value":NaN}',b'{"x":Infinity}',b'{"x":1e309}',b'{"x":1,"x":2}'):
        with mock.patch.object(net,"get",return_value=body):
            try:net.get_json("https://example.test/data")
            except net.FetchError:pass
            else:raise AssertionError("malformed JSON object must be explicit source gap")
    print("ok JSON root shape and nonfinite numbers fail closed")


def test_ticker_cache_reuse_and_mutation_isolation():
    with tempfile.TemporaryDirectory() as tmp:
        cache_path=Path(tmp)/"ticker-map.json"
        cache_path.write_text('{"AAPL":"0000320193"}',encoding="utf-8")
        original=Path.read_text
        reads=[]
        def counted(p,*args,**kwargs):
            if p==cache_path:reads.append(p)
            return original(p,*args,**kwargs)
        with (mock.patch.object(sec_companyfacts,"_TICKER_CACHE_PATH",cache_path),
              mock.patch.object(Path,"read_text",counted)):
            first=sec_companyfacts._read_ticker_cache()
            first["AAPL"]="invalid"
            assert sec_companyfacts._read_ticker_cache()=={"AAPL":"0000320193"}
            assert len(reads)==1, f"cache file parsed {len(reads)} times"
            replacement=Path(tmp)/"replace.json"
            replacement.write_text('{"MSFT":"0000789019"}',encoding="utf-8")
            replacement.replace(cache_path)
            assert sec_companyfacts._read_ticker_cache()=={"MSFT":"0000789019"}
            assert len(reads)==2
    print("ok hot cache reuse, caller mutation isolation, replacement invalidation")


def test_ticker_cache_expiry_and_atomic_concurrent_refresh():
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"ticker.json"
        with mock.patch.object(sec_companyfacts,"_TICKER_CACHE_PATH",path):
            payloads=[{f"TEST{i}":f"{i+1:010d}"} for i in range(8)]
            with ThreadPoolExecutor(max_workers=4) as pool:
                list(pool.map(sec_companyfacts._write_ticker_cache,payloads))
            assert sec_companyfacts._read_ticker_cache() in payloads
            assert sorted(x.name for x in Path(tmp).iterdir())==[path.name]
            now=time.time()
            os.utime(path,(now,now-8*86400))
            assert sec_companyfacts._read_ticker_cache()=={}
            os.utime(path,(now,now+86400))
            assert sec_companyfacts._read_ticker_cache()=={}
    print("ok atomic concurrent cache refresh, expiry and future mtime rejected")


def test_ticker_conflicting_identity_not_last_write_wins():
    payload={"fields":["ticker","cik"],"data":[["AAPL",320193],["aapl",320193],
                 ["DUP",123],["dup",456],["DUP",123]]}
    assert sec_companyfacts._parse_ticker_cik_map(payload)=={"AAPL":"0000320193"}
    print("ok conflicting ticker identities stay unknown")


def main() -> int:
    test_incomplete_read_retries()
    test_incomplete_read_exhaustion_is_fetch_error()
    test_complete_json_with_missing_chunk_terminator_is_accepted()
    test_body_decode_errors_retry_as_fetch_errors()
    test_sec_ticker_map_uses_compact_exchange_payload()
    test_sec_ticker_map_falls_back_to_legacy_payload()
    test_sec_ticker_map_reuses_fresh_cache()
    test_sec_ticker_cache_ignores_malformed_rows()
    test_sec_ticker_parser_ignores_non_object_payload()
    test_sec_companyfacts_uses_bounded_retries()
    test_json_non_object_or_nonfinite_is_source_gap()
    test_ticker_cache_reuse_and_mutation_isolation()
    test_ticker_cache_expiry_and_atomic_concurrent_refresh()
    test_ticker_conflicting_identity_not_last_write_wins()
    print("mira_data_net_tests: pass")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
