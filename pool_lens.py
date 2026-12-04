"""Pool Lens: compare evidence across Solana liquidity pools, read-only."""
import argparse
import datetime as dt
import html
import json
import os
import re
import sys
import urllib.error
import urllib.request
from decimal import Decimal, InvalidOperation
from pathlib import Path

MINT = re.compile(r'[1-9A-HJ-NP-Za-km-z]{32,44}\Z')
WSOL = 'So11111111111111111111111111111111111111112'

def num(value):
    try:
        d = Decimal(str(value))
        return d if d.is_finite() and d >= 0 else None
    except InvalidOperation:
        return None

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def fetch(mint, pages, source):
    keyname = {'demo':'COINGECKO_DEMO_API_KEY','pro':'COINGECKO_PRO_API_KEY'}
    base = {'demo':'https://api.coingecko.com/api/v3/onchain',
            'pro':'https://pro-api.coingecko.com/api/v3/onchain',
            'terminal':'https://api.geckoterminal.com/api/v2'}[source]
    headers = {'Accept':'application/json','User-Agent':'PoolLens/0.1'}
    if source in keyname:
        key = os.getenv(keyname[source])
        if not key:
            raise ValueError('Missing environment variable ' + keyname[source])
        headers['x-cg-'+source+'-api-key'] = key
    seen = set()
    rows = []
    opener = urllib.request.build_opener(NoRedirect)
    for page in range(1, pages + 1):
        url = f'{base}/networks/solana/tokens/{mint}/pools?page={page}'
        with opener.open(urllib.request.Request(url,headers=headers),timeout=12) as response:
            items = json.load(response)['data']
        if not isinstance(items,list):
            raise ValueError('Unexpected pool response')
        fresh = [item for item in items if item.get('id') not in seen]
        seen.update(item.get('id') for item in fresh)
        rows.extend(fresh)
        if len(items) < 20 or not fresh:
            break
    return rows

def side(row,mint):
    for label in ('base','quote'):
        identifier = ((row.get('relationships') or {}).get(label+'_token') or {}).get('data') or {}
        if identifier.get('id') == 'solana_'+mint:
            return label
    return None

def analyze(rows,mint,source):
    pools, seen = [], set()
    for row in rows:
        a = row.get('attributes') or {}
        address = a.get('address')
        if not isinstance(address,str) or not MINT.fullmatch(address) or address in seen:
            continue
        s = side(row,mint)
        if not s:
            continue
        seen.add(address)
        price = num(a.get(s+'_token_price_usd'))
        reserve = num(a.get('reserve_in_usd'))
        volume = num((a.get('volume_usd') or {}).get('h24'))
        pools.append({'address':address,'name':str(a.get('name') or address),'side':s,
                      'price':price if price else None,'reserve':reserve,'volume24h':volume})
    pools.sort(key=lambda x:(-(x['reserve'] or 0),x['address']))
    contributors = [p for p in pools if p['price'] and (p['reserve'] or 0) >= 1000]
    reserve = sum((p['reserve'] or 0 for p in pools),Decimal(0))
    priced_reserve = sum((p['reserve'] for p in contributors),Decimal(0))
    median = None
    accumulated = Decimal(0)
    for p in sorted(contributors,key=lambda p:p['price']):
        accumulated += p['reserve']
        if accumulated * 2 >= priced_reserve:
            median = p['price']
            break
    spread = ((max(p['price'] for p in contributors) / min(p['price'] for p in contributors)-1)*100
              if len(contributors)>1 else None)
    largest = (pools[0]['reserve'] or 0)*100/reserve if reserve else None
    flags = []
    if len(contributors) < 2: flags.append('Less than two priced pools with at least $1,000 reserve.')
    if largest is not None and largest >= 85: flags.append('At least 85% of observed reserve is in one pool.')
    if spread is not None and spread >= 5: flags.append('Priced pools disagree by at least 5%.')
    if reserve and priced_reserve < reserve/2: flags.append('Less than half the observed reserve supports the price estimate.')
    if any(p['reserve'] is None for p in pools): flags.append('Some pools have missing reserve data.')
    if not pools: flags.append('No matching pools in the source response.')
    return {'mint':mint,'source':source,'pool_count':len(pools),'priced_pool_count':len(contributors),
            'reserve':reserve,'priced_reserve':priced_reserve,'largest_pool_percent':largest,
            'reserve_weighted_median_usd':median,'spread_percent':spread,'flags':flags,'pools':pools}

def report(data):
    esc = lambda v: html.escape(str(v))
    def fmt(value,n=2):
        return 'n/a' if value is None else f'{value:,.{n}f}'
    flags = ''.join(f'<li>{esc(f)}</li>' for f in data['flags']) or '<li>No threshold crossed in this sample.</li>'
    table = ''.join(f'<tr><th scope="row"><a href="https://www.geckoterminal.com/solana/pools/{p["address"]}">{esc(p["name"])}</a><small>{esc(p["address"])}</small></th><td>{esc(p["side"])}</td><td>{fmt(p["price"],8)}</td><td>{fmt(p["reserve"])}</td><td>{fmt(p["volume24h"])}</td></tr>' for p in data['pools'][:60])
    metrics = ''.join(f'<section><strong>{esc(value)}</strong><span>{label}</span></section>' for label,value in [
        ('Priced pools',data['priced_pool_count']),('Observed reserves (USD)',fmt(data['reserve'])),
        ('Largest pool share (%)',fmt(data['largest_pool_percent'])),('Price spread (%)',fmt(data['spread_percent']))])
    return f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Pool Lens · Solana market data audit</title>
<style>
*{{box-sizing:border-box}}body{{background:#0d1620;color:#ecf5fa;font:16px system-ui;margin:0}}main{{max-width:1100px;margin:auto;padding:44px 24px}}h1{{font-size:clamp(40px,8vw,84px);margin:12px 0;letter-spacing:-.06em}}h2{{margin:32px 0 12px}}.eyebrow{{letter-spacing:.16em;color:#68eeb6;font-weight:750}}p,small,span{{color:#b1c6d5}}a{{color:#78e7c0}}code,small{{overflow-wrap:anywhere}}small{{display:block;margin-top:6px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(165px,1fr));gap:12px;margin:24px 0}}section{{padding:14px;border:1px solid #365164;border-radius:14px;background:#142331}}strong{{display:block;font-size:1.3em}}.table{{overflow:auto}}table{{width:100%;border-collapse:collapse;text-align:left}}th,td{{padding:12px;border-bottom:1px solid #365164}}.notice{{border-left:4px solid #68eeb6;padding-left:14px}}
</style><main><div class="eyebrow">SOLANA DATA QUALITY · READ ONLY</div><h1>Pool Lens</h1>
<p>Mint <code>{esc(data['mint'])}</code></p><p>Source: {esc(data['source'])} · Rendered {esc(data['rendered_at'])}</p>
<div class="grid">{metrics}</div><h2>Price evidence</h2><p class="notice">Reserve-weighted median: <strong>{fmt(data['reserve_weighted_median_usd'],8)} USD</strong>Only priced pools with at least $1,000 observed reserve are included. This is not a trade quote.</p><ul>{flags}</ul>
<h2>Observed pools</h2><div class="table"><table><thead><tr><th scope="col">Pool</th><th scope="col">Token side</th><th scope="col">Price (USD)</th><th scope="col">Reserve (USD)</th><th scope="col">24h volume (USD)</th></tr></thead><tbody>{table}</tbody></table></div>
<p>Point-in-time sample, not an audit of token contracts or a guarantee of liquidity. Data powered by <a href="https://www.coingecko.com/en/api">CoinGecko</a> / <a href="https://www.geckoterminal.com/">GeckoTerminal</a>.</p></main></html>'''

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mint',nargs='?',default=WSOL)
    ap.add_argument('--source',choices=['demo','pro','terminal'],default='terminal')
    ap.add_argument('--pages',choices=range(1,4),type=int,default=1)
    ap.add_argument('--input',type=Path,help='Offline snapshot or explicit synthetic fixture')
    ap.add_argument('--snapshot-out',type=Path)
    ap.add_argument('--html',type=Path)
    args=ap.parse_args()
    if not MINT.fullmatch(args.mint): ap.error('Expected a Solana mint address in base58.')
    try:
        snapshot = json.loads(args.input.read_text()) if args.input else {'data':fetch(args.mint,args.pages,args.source),'source':'CoinGecko '+args.source,'mint':args.mint}
        if snapshot.get('mint') and snapshot['mint'] != args.mint:
            raise ValueError('Snapshot mint does not match requested mint')
        if not isinstance(snapshot.get('data'),list):
            raise ValueError('Snapshot must contain a data list')
        if args.snapshot_out:
            args.snapshot_out.write_text(json.dumps(snapshot,ensure_ascii=False,indent=2))
        data=analyze(snapshot['data'],args.mint,snapshot.get('source','Offline fixture'))
        data['rendered_at']=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
        if args.html: args.html.write_text(report(data),encoding='utf-8')
        print(json.dumps(data,default=str,ensure_ascii=False,indent=2))
    except urllib.error.HTTPError as e:
        print(f'Data request failed (HTTP {e.code}); no values fabricated.',file=sys.stderr)
        return 1
    except (ValueError,OSError,KeyError,TypeError,AttributeError) as e:
        print(f'Unable to produce report: {type(e).__name__}',file=sys.stderr)
        return 1
    return 0

if __name__=='__main__':
    sys.exit(main())
