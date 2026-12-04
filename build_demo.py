"""Bundle the two measured samples into one portable HTML comparison."""
from html import escape
from pathlib import Path

root=Path(__file__).parent
d=root
documents=[escape((d/name).read_text(encoding='utf-8'),quote=True) for name in ('live.html','usdc.html')]
page=f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Pool Lens | Snapshot Explorer</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#0d1620;color:#ebf5f8;font:16px system-ui}}header{{max-width:1100px;margin:auto;padding:20px 24px 10px}}header p{{margin:3px 0 13px;color:#b1c6d5}}strong{{letter-spacing:.09em;color:#68eeb6}}button{{background:#15293a;color:#e9f6fc;border:1px solid #436077;border-radius:8px;padding:9px 16px;font:inherit;cursor:pointer}}button[aria-pressed="true"]{{background:#73e5b9;color:#0b2119;border-color:#73e5b9;font-weight:750}}button+button{{margin-left:6px}}iframe{{display:block;border:0;width:100%;height:calc(100dvh - 130px);min-height:550px}}iframe[hidden]{{display:none}}
</style></head>
<body><header><strong>SNAPSHOT EXPLORER</strong><p>Two real Solana market samples. No wallet connection. No trades.</p>
<button type="button" aria-pressed="true" aria-controls="wsol" data-show="wsol">Wrapped SOL</button><button type="button" aria-pressed="false" aria-controls="usdc" data-show="usdc">USDC</button></header>
<iframe sandbox="allow-popups" id="wsol" title="Wrapped SOL pool audit" srcdoc="{documents[0]}"></iframe>
<iframe sandbox="allow-popups" id="usdc" hidden title="USDC pool audit" srcdoc="{documents[1]}"></iframe>
<script>
const buttons = [...document.querySelectorAll("button[data-show]")];
for (const button of buttons) {{
  button.addEventListener("click", () => {{
    for (const item of buttons) {{
      const active = item === button;
      item.setAttribute("aria-pressed", active);
      document.getElementById(item.dataset.show).hidden = !active;
    }}
  }});
}}
</script></body></html>"""
(d/'index.html').write_text(page,encoding='utf-8')
