"""Yahoo Finance v8 chart adapter -> canonical ``market_price``.

Historical normalization only without verified acquisition entitlement. The
R12 source gate blocks automated acquisition before transport. This is NOT a
fundamentals fact source (arch doc §7). Pure normalization returns an in-memory
OHLCV series and derived snapshot claims; R12 does not permit new persistence.
"""

from __future__ import annotations

import datetime as _dt
from typing import Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .. import net, cutoff
from ..canonical import POSTURES, CanonicalRecord, FetchResult

CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
SERIES_COLUMNS = ["date", "open", "high", "low", "close", "adjclose", "volume"]


def fetch_market_price(
    symbol: str,
    *,
    as_of: Optional[str] = None,
    market_scope: str = "US",
    range_: str = "1y",
    interval: str = "1d",
) -> FetchResult:
    as_of = cutoff.as_of_date(as_of)
    historical = as_of < _dt.date.today().isoformat()
    if historical:
        # Relative ranges are anchored to the time of the HTTP request, not
        # the research date. Ask for a historical window, then gate rows too.
        spans = {"5d": 7, "1mo": 35, "3mo": 100, "6mo": 190,
                 "1y": 370, "2y": 735, "5y": 1835, "10y": 3670}
        if range_ not in spans or interval != "1d":
            raise net.FetchError("technical_source_gap: unsupported historical range/interval")
        day = _dt.date.fromisoformat(as_of)
        start = _dt.datetime.combine(day - _dt.timedelta(days=spans[range_]), _dt.time(), _dt.timezone.utc)
        end = _dt.datetime.combine(day + _dt.timedelta(days=2), _dt.time(), _dt.timezone.utc)
        query = f"?interval={interval}&period1={int(start.timestamp())}&period2={int(end.timestamp())}"
    else:
        query = f"?interval={interval}&range={range_}"
    url = CHART_URL.format(symbol=symbol) + query
    # Defense in depth: do not let a fixture replacing get_json silently turn
    # this route back into an authorized market-pricing source.
    net.require_automated_source(url)
    return normalize_chart_payload(net.get_json(url), symbol, as_of=as_of,
                                   market_scope=market_scope, range_=range_,
                                   interval=interval, url=url)


def normalize_chart_payload(payload: dict, symbol: str, *, as_of: str,
                            market_scope: str = "US", range_: str = "1y",
                            interval: str = "1d", url: str = "mock://historical-fixture") -> FetchResult:
    # Pure historical payload normalization; no acquisition or storage grant.
    as_of = cutoff.as_of_date(as_of)
    historical = as_of < _dt.date.today().isoformat()
    if not isinstance(payload, dict) or not isinstance(payload.get("chart"), dict):
        raise net.FetchError(f"technical_source_gap: malformed chart for {symbol}", url=url)
    chart = payload["chart"]
    if chart.get("error"):
        raise net.FetchError(f"technical_source_gap: Yahoo error for {symbol}: {chart['error']}")
    result = chart.get("result")
    if not result:
        raise net.FetchError(f"technical_source_gap: empty chart for {symbol}")

    r = result[0]
    meta = r.get("meta", {})
    ts = r.get("timestamp") or []
    ind = r.get("indicators", {})
    quote = (ind.get("quote") or [{}])[0]
    adj = (ind.get("adjclose") or [{}])[0].get("adjclose")

    timezone_name = meta.get("exchangeTimezoneName")
    try:
        tz = ZoneInfo(timezone_name) if timezone_name else _dt.timezone.utc
    except (ZoneInfoNotFoundError, ValueError, TypeError):
        tz = _dt.timezone.utc
    rows = sorted(
        (r for r in _series_rows(ts, quote, adj, tz=tz)
         if cutoff.on_or_before(r.get("date"), as_of)),
        key=lambda r: r["date"],
    )
    if not rows:
        raise net.FetchError(f"technical_source_gap: no usable bars for {symbol}")

    currency = meta.get("currency")
    last_date = rows[-1]["date"]
    posture = POSTURES["yahoo_chart"]
    sym = symbol.upper()

    def mp(metric, value, unit):
        if value is None:
            return None
        return CanonicalRecord(
            family="market_price", research_object=sym, market_scope=market_scope,
            metric=metric, value=value, unit=unit, currency=currency if unit == currency else None,
            period=last_date, period_type="point_in_time", as_of_date=as_of,
            source_date=last_date, posture=posture, url_or_path=url,
            provenance={"exchange": meta.get("fullExchangeName"), "range": range_,
                        "interval": interval, "exchange_timezone": str(tz),
                        "historical_revision_vintage": "unknown" if historical else "not_applicable"},
        )

    # A current metadata snapshot is not a historical daily close. Bind
    # close and volume to the same validated bar on both current and past dates.
    records = [
        mp("last_close", rows[-1]["close"], currency or "USD"),
        mp("last_volume", rows[-1]["volume"], "shares"),
    ]
    if len(rows) >= 252:
        last_year = rows[-252:]
        if all(r["high"] is not None and r["low"] is not None for r in last_year):
            records.extend([
                mp("fifty_two_week_high", max(r["high"] for r in last_year), currency or "USD"),
                mp("fifty_two_week_low", min(r["low"] for r in last_year), currency or "USD"),
            ])
    records = [r_ for r_ in records if r_ is not None]

    series = {"name": f"market_price-{sym}", "columns": SERIES_COLUMNS, "rows": rows}
    return FetchResult(records, series=series)


def _series_rows(ts: list, quote: dict, adj, *, tz=_dt.timezone.utc) -> list[dict]:
    opens, highs = quote.get("open") or [], quote.get("high") or []
    lows, closes = quote.get("low") or [], quote.get("close") or []
    vols = quote.get("volume") or []
    rows = []
    for i, t in enumerate(ts):
        close = _at(closes, i)
        if close is None:  # skip non-trading / null bars
            continue
        rows.append({
            "date": _dt.datetime.fromtimestamp(t, tz=tz).date().isoformat(),
            "open": _at(opens, i), "high": _at(highs, i), "low": _at(lows, i),
            "close": close, "adjclose": _at(adj or [], i), "volume": _at(vols, i),
        })
    return rows


def _at(seq, i):
    return seq[i] if i < len(seq) else None
