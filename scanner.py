from __future__ import annotations

import asyncio
from typing import Any

import httpx

BASE = "https://fapi.binance.com"

class ShortScanner:
    """Read-only heuristic scanner for Binance USD-M USDT perpetual futures."""

    def __init__(self):
        self.timeout = httpx.Timeout(12.0, connect=6.0)
        self.sem = asyncio.Semaphore(8)

    async def get(self, client: httpx.AsyncClient, path: str, params: dict | None = None):
        async with self.sem:
            response = await client.get(BASE + path, params=params)
            response.raise_for_status()
            return response.json()

    async def scan_symbol(self, client: httpx.AsyncClient, symbol: str, ticker: dict, funding: dict):
        try:
            oi, taker = await asyncio.gather(
                self.get(client, "/futures/data/openInterestHist", {"symbol": symbol, "period": "5m", "limit": 2}),
                self.get(client, "/futures/data/takerlongshortRatio", {"symbol": symbol, "period": "5m", "limit": 2}),
            )
            if not isinstance(oi, list) or len(oi) < 2 or not isinstance(taker, list) or not taker:
                return None
            old_oi = float(oi[-2].get("sumOpenInterest", 0) or 0)
            new_oi = float(oi[-1].get("sumOpenInterest", 0) or 0)
            buy = float(taker[-1].get("buyVol", 0) or 0)
            sell = float(taker[-1].get("sellVol", 0) or 0)
            total = buy + sell
            if old_oi <= 0 or total <= 0:
                return None
            oi_change = (new_oi / old_oi - 1) * 100
            sell_share = sell / total * 100
            price_change = float(ticker.get("priceChangePercent", 0) or 0)
            fund = float(funding.get("lastFundingRate", 0) or 0) * 100
            # Weighted ranking heuristic; it is not a probability or a trade signal.
            sell_score = max(0.0, min(100.0, (sell_share - 50) * 5))
            oi_score = max(0.0, min(100.0, oi_change * 10))
            price_score = max(0.0, min(100.0, -price_change * 5))
            funding_score = max(0.0, min(100.0, -fund * 2000))
            score = round(0.40 * sell_score + 0.30 * oi_score + 0.20 * price_score + 0.10 * funding_score, 1)
            if sell_share <= 50 or oi_change <= 0:
                return None
            return {
                "symbol": symbol, "score": score, "sell_share": round(sell_share, 1),
                "oi_change": round(oi_change, 3), "price_change_24h": round(price_change, 2),
                "funding_rate_pct": round(fund, 5),
                "evidence": ["Taker sell volume exceeds buy volume", "Open interest increased over the latest 5-minute interval"],
                "caveat": "Taker sells can include closing longs; public data cannot prove new short positions."
            }
        except (httpx.HTTPError, ValueError, TypeError, KeyError):
            return None

    async def scan(self) -> dict[str, Any]:
        limits = httpx.Limits(max_connections=20, max_keepalive_connections=10)
        async with httpx.AsyncClient(timeout=self.timeout, limits=limits) as client:
            exchange, tickers, premiums = await asyncio.gather(
                self.get(client, "/fapi/v1/exchangeInfo"),
                self.get(client, "/fapi/v1/ticker/24hr"),
                self.get(client, "/fapi/v1/premiumIndex"),
            )
            eligible = {
                item["symbol"] for item in exchange.get("symbols", [])
                if item.get("status") == "TRADING"
                and item.get("contractType") == "PERPETUAL"
                and item.get("quoteAsset") == "USDT"
            }
            ticker_map = {x["symbol"]: x for x in tickers if x.get("symbol") in eligible}
            funding_map = {x["symbol"]: x for x in premiums if x.get("symbol") in eligible}
            symbols = sorted(eligible & ticker_map.keys())
            tasks = [self.scan_symbol(client, s, ticker_map[s], funding_map.get(s, {})) for s in symbols]
            results = await asyncio.gather(*tasks)
            candidates = [x for x in results if x is not None]
            candidates.sort(key=lambda x: x["score"], reverse=True)
            return {"markets_scanned": len(symbols), "candidates_found": len(candidates), "top5": candidates[:5]}
