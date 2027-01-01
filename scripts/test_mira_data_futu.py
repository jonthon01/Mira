#!/usr/bin/env python3
"""Regression tests for the optional Futu OpenD adapter.

The tests use a fake ``futu`` module, so they do not require OpenD, credentials,
market-data entitlements, or the optional ``futu-api`` package.
"""

from __future__ import annotations

import os
import datetime as dt
import sys
import types
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.mira_data import __main__ as cli
from tools.mira_data import config, net
from tools.mira_data.adapters import futu_opend


class FakeQuoteContext:
    def __init__(self, host: str, port: int):
        self.host = host
        self.port = port
        self.closed = False

    def set_keep_alive(self, _enabled: bool) -> None:
        pass

    def set_conn_timeout(self, _timeout: float) -> None:
        pass

    def close(self) -> None:
        self.closed = True

    def get_market_snapshot(self, codes: list[str]):
        return 0, [
            {
                "code": codes[0],
                "name": "Apple",
                "update_time": "2026-07-02 15:59:00",
                "last_price": "200.5",
                "open_price": "198.0",
                "high_price": "201.0",
                "low_price": "197.5",
                "prev_close_price": "199.0",
                "volume": "123456",
                "turnover": "24691200",
                "turnover_rate": "0.5",
                "suspension": False,
            }
        ]


def _fake_futu_module() -> types.SimpleNamespace:
    return types.SimpleNamespace(RET_OK=0, OpenQuoteContext=FakeQuoteContext)


def test_missing_optional_dependency_is_source_gap() -> None:
    with mock.patch.dict(sys.modules, {"futu": None}):
        try:
            futu_opend.probe()
        except net.FetchError as exc:
            assert "futu_dependency_gap" in str(exc)
        else:
            raise AssertionError("expected FetchError when futu-api is missing")

    print("ok missing futu-api reports a source gap")


def test_normalize_code_uses_default_market() -> None:
    with mock.patch.dict(os.environ, {"MIRA_FUTU_DEFAULT_MARKET": "HK"}, clear=False):
        config.reset_cache()
        assert futu_opend._normalize_code("00700") == "HK.00700"
        assert futu_opend._normalize_code("us.aapl") == "US.AAPL"

    print("ok Futu symbols use default market only when unprefixed")


def test_market_snapshot_maps_canonical_records() -> None:
    env = {
        "MIRA_FUTU_HOST": "127.0.0.1",
        "MIRA_FUTU_PORT": "11111",
        "MIRA_FUTU_DEFAULT_MARKET": "US",
    }
    with (
        mock.patch.dict(os.environ, env, clear=False),
        mock.patch.dict(sys.modules, {"futu": _fake_futu_module()}),
    ):
        config.reset_cache()
        result = futu_opend.fetch_market_price("AAPL", as_of="2026-07-02")

    metrics = {record.metric: record for record in result.records}
    assert metrics["last_price"].value == 200.5
    assert metrics["last_price"].research_object == "US.AAPL"
    assert metrics["last_price"].posture.source_id == "futu_opend_local"
    assert metrics["volume"].unit == "shares"
    print("ok Futu market snapshot maps to canonical records")


def test_default_market_provider_routes_generic_market_price() -> None:
    with mock.patch.dict(os.environ, {"MIRA_MARKET_DATA_DEFAULT_SOURCE": "futu_opend"}, clear=False):
        config.reset_cache()
        assert cli._effective_fetch_family("market_price") == "futu_market_price"
        assert cli._effective_fetch_family("company_financials") == "company_financials"

    print("ok configured default provider routes generic market_price")


def _bar(day, close, code="US.AAPL"):
    return {"code":code,"time_key":day,"open":close,"high":close+1,
            "low":close-1,"close":close,"volume":0,"turnover":0}


def _historical_fake(pages):
    ctx=mock.Mock()
    ctx.request_history_kline.side_effect=pages
    ft=types.SimpleNamespace(RET_OK=0,KLType=types.SimpleNamespace(K_DAY="day",K_1M="minute"),
                             AuType=types.SimpleNamespace(QFQ="qfq"))
    return ctx,ft


def test_history_pagination_and_same_key_dedup():
    a=_bar("2026-07-01 00:00:00",10)
    b=_bar("2026-07-02 00:00:00",11)
    ctx,ft=_historical_fake([(0,[a],b"next"),(0,[a,b],None)])
    with mock.patch.object(futu_opend,"_quote_context",return_value=(ctx,"mock://futu",ft)):
        r=futu_opend.fetch_historical_bars("US.AAPL",as_of="2026-07-02",ktype="K_DAY")
    assert len(r.series["rows"])==2
    assert r.records[0].value==11
    assert ctx.request_history_kline.call_count==2
    assert ctx.request_history_kline.call_args.kwargs["page_req_key"]==b"next"
    ctx.close.assert_called_once()
    print("ok full history pagination and exact duplicates")


def test_history_repeated_key_or_conflict_blocks():
    a=_bar("2026-07-01 00:00:00",10)
    for pages in ([(0,[a],b"k"),(0,[a],b"k")],
                  [(0,[a],b"k"),(0,[_bar("2026-07-01 00:00:00",99)],None)]):
        ctx,ft=_historical_fake(pages)
        with mock.patch.object(futu_opend,"_quote_context",return_value=(ctx,"mock://futu",ft)):
            try:futu_opend.fetch_historical_bars("US.AAPL",as_of="2026-07-02")
            except net.FetchError:pass
            else:raise AssertionError("duplicate page cursor or conflicting bar must block")
        ctx.close.assert_called_once()
    print("ok repeated cursor or conflicting bar blocks")


def test_history_preserves_intraday_identity_and_cutoff():
    ctx,ft=_historical_fake([(0,[_bar("2026-07-02 09:30:00",10),_bar("2026-07-02 09:31:00",11)],None)])
    with mock.patch.object(futu_opend,"_quote_context",return_value=(ctx,"mock://futu",ft)):
        r=futu_opend.fetch_historical_bars("US.AAPL",as_of="2026-07-02",ktype="K_1M")
    assert [x["time_key"] for x in r.series["rows"]]==["2026-07-02 09:30:00","2026-07-02 09:31:00"]
    for row in (_bar("2026-07-03 09:30:00",30),_bar("2026-07-02 09:30:00",30,"US.OTHER")):
        ctx,ft=_historical_fake([(0,[row],None)])
        with mock.patch.object(futu_opend,"_quote_context",return_value=(ctx,"mock://futu",ft)):
            try:futu_opend.fetch_historical_bars("US.AAPL",as_of="2026-07-02")
            except net.FetchError:pass
            else:raise AssertionError("future or wrong instrument bar must block")
        ctx.close.assert_called_once()
    print("ok intraday identity and date/instrument boundary")


def test_snapshot_wrong_identity_or_missing_time_is_gap():
    for row in ({"code":"US.OTHER","update_time":"2026-07-02 15:00:00","last_price":10},
                {"code":"US.AAPL","last_price":10}):
        ctx=mock.Mock();ctx.get_market_snapshot.return_value=(0,[row])
        ft=types.SimpleNamespace(RET_OK=0)
        with mock.patch.object(futu_opend,"_quote_context",return_value=(ctx,"mock://futu",ft)):
            try:futu_opend.fetch_market_price("US.AAPL",as_of="2026-07-02")
            except net.FetchError:pass
            else:raise AssertionError("unverified snapshot identity must block")
        ctx.close.assert_called_once()
    print("ok snapshot missing date or wrong instrument blocks")


def test_option_expiry_is_not_source_date():
    today=dt.date.today().isoformat()
    future=(dt.date.today()+dt.timedelta(days=60)).isoformat()
    ctx=mock.Mock();ctx.get_option_chain.return_value=(0,[{"code":"SYNTH.OPTION","strike_time":future}])
    ft=types.SimpleNamespace(RET_OK=0)
    with mock.patch.object(futu_opend,"_quote_context",return_value=(ctx,"mock://futu",ft)):
        r=futu_opend.fetch_option_chain("US.AAPL",as_of=today)
    assert r.records[0].source_date==today
    assert r.records[0].provenance["first_expiry"]==future
    with mock.patch.object(futu_opend,"_quote_context") as connect:
        try:futu_opend.fetch_option_chain("US.AAPL",as_of="2020-01-01")
        except net.FetchError:pass
        else:raise AssertionError("live chain is not a historical vintage")
        connect.assert_not_called()
    print("ok option expiry separate from retrieval date; historical gap")


def main() -> int:
    test_missing_optional_dependency_is_source_gap()
    test_normalize_code_uses_default_market()
    test_market_snapshot_maps_canonical_records()
    test_default_market_provider_routes_generic_market_price()
    test_history_pagination_and_same_key_dedup()
    test_history_repeated_key_or_conflict_blocks()
    test_history_preserves_intraday_identity_and_cutoff()
    test_snapshot_wrong_identity_or_missing_time_is_gap()
    test_option_expiry_is_not_source_date()
    print("mira_data_futu_tests: pass")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
