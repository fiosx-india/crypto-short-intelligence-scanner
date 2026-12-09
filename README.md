# Crypto Short Intelligence Scanner

A read-only, mobile-friendly dashboard for Binance USD-M Futures. It discovers trading USDT perpetual contracts and ranks up to five symbols showing both taker sell dominance and rising open interest.

## Features
- Discovers eligible USDT perpetual contracts from Binance exchange metadata.
- Combines 5-minute taker buy/sell volume, 5-minute open-interest change, 24-hour price change and current funding context.
- Displays only the top five qualifying candidates.
- Background refresh every five minutes; dashboard refreshes every ten seconds.
- No exchange API keys and no order placement.

## Run locally
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn app:app --reload
```
Open http://127.0.0.1:8000.

## Deploy
A Render Blueprint file (`render.yaml`) is included. Connect this GitHub repository in Render and deploy the detected web service.

## Scoring and limitations
The score is a transparent heuristic (40% taker sell dominance, 30% rising open interest, 20% 24-hour price weakness, 10% funding context). It is **not a probability**, not a validated predictor, and not a recommendation to trade. Taker sells may represent long-position closures rather than new short openings. Public aggregate data cannot identify individual traders or prove position intent. Binance may rate-limit or restrict public endpoints; incomplete symbol data is omitted. Research only; no trades are executed.
