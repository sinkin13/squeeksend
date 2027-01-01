#!/usr/bin/env python3
"""Cek wallet di stowaways.ink/check pakai browser."""
import json, re, sys, time
from playwright.sync_api import sync_playwright
from eth_account import Account

FILES = [
    "/root/.hermes/profiles/openclaw/cache/documents/doc_170160809e2e_sin 80.txt",
    "/root/.hermes/profiles/openclaw/cache/documents/doc_dd744c63f78c_SIN50.txt",
]
OUT = "/root/squeek/stowaway_results.json"
LIMIT = int(sys.argv[1]) if len(sys.argv) > 1 else 5


def wallets():
    seen, out = set(), []
    for f in FILES:
        raw = open(f, encoding="utf-8", errors="ignore").read()
        for k in re.findall(r"0x[a-fA-F0-9]{64}", raw):
            if k.lower() in seen:
                continue
            seen.add(k.lower())
            try:
                out.append({"address": Account.from_key(k).address, "key": k, "src": f.split("/")[-1][:14]})
            except Exception:
                pass
    return out


def main():
    ws = wallets()
    print(f"  wallet total: {len(ws)} · cek {LIMIT} dulu", flush=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True, args=["--no-sandbox"])
        ctx = b.new_context(viewport={"width": 1200, "height": 1000})
        pg = ctx.new_page()
        pg.goto("https://stowaways.ink/check", wait_until="domcontentloaded", timeout=90000)
        time.sleep(4)
        # cari input
        inp = None
        for sel in ['input[placeholder*="0x"]', 'input[type="text"]', 'input']:
            inp = pg.query_selector(sel)
            if inp:
                break
        print(f"  input: {bool(inp)}", flush=True)
        if not inp:
            print("  ❌ input tidak ketemu")
            b.close()
            return
        results = []
        for i, w in enumerate(ws[:LIMIT], 1):
            inp.fill("")
            inp.type(w["address"], delay=5)
            pg.keyboard.press("Enter")
            time.sleep(3.5)
            body = pg.inner_text("body")
            results.append({"address": w["address"], "src": w["src"], "body": body[:500]})
            print(f"\n  [{i}] {w['address']}", flush=True)
            # tampilkan bagian yang relevan
            snippet = re.sub(r"\s+", " ", body)
            print("     ", snippet[:400], flush=True)
        b.close()
        json.dump(results, open(OUT, "w"), indent=1)


if __name__ == "__main__":
    main()
