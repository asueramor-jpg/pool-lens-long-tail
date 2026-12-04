# Pool Lens · a read-only Solana data-quality agent
Pool Lens answers “Is this price corroborated by multiple liquid pools, or does it rest on one market?” It finds pools by **Solana mint, not ticker**, normalizes token orientation, removes duplicate pools, and reports reserve-weighted median USD price, price disagreement, reserve concentration and missing evidence.

## Reproduce
Requires Python 3.10+, no third-party packages. No wallet and no transactions.
```sh
python -m unittest -v
python pool_lens.py --input wsol-snapshot.json --html report.html
python pool_lens.py --source terminal --pages 2 --html fresh.html
```
The included snapshot came from the public GeckoTerminal Onchain API at build time. Open `live.html` for the pre-rendered demo. The CLI always emits machine-readable JSON to stdout.

## How CoinGecko API is used
The CoinGecko Onchain API endpoint `GET /networks/solana/tokens/{mint}/pools` is the primary data model. Set `COINGECKO_DEMO_API_KEY` or `COINGECKO_PRO_API_KEY` in your process environment and choose `--source demo` or `--source pro`. `terminal` is the public GeckoTerminal-compatible mode; it was live-tested. The authenticated CoinGecko mode needs a valid key and has not been live-tested. No secret is stored in the package.

## How Solana is used
The report is specifically about Solana network pool and token addresses. Only pools whose base or quote token matches the supplied mint exactly are counted. Every row links to its source pool. No wallet interaction.

## Interpretation
The price uses only pools with a valid positive price and at least $1,000 reported reserve. Concentration and standard spread thresholds are human-visible flags, not security assessments or investment recommendations. The result covers at most the returned pages and is not an executable quote. Missing values are not silently assumed to be prices. All work in this draft is new for Long Tail; it has not been submitted or published.

Reference: https://docs.coingecko.com/reference/top-pools-contract-address

## Submission demo
Open [Snapshot Explorer](index.html), then switch between Wrapped SOL and USDC to compare the two saved measurements. The interface was verified in Chromium, including switching back to Wrapped SOL; both samples display 20 traceable pool rows.

| Wrapped SOL | USDC |
| --- | --- |
| ![Wrapped SOL report](01-wrapped-sol.png) | ![USDC report](02-usdc.png) |
