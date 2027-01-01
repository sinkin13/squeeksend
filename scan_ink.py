#!/usr/bin/env python3
"""Cek wallet SIN80 + SIN50 di jaringan Ink (57073)."""
import json, re, subprocess
from concurrent.futures import ThreadPoolExecutor
from eth_account import Account

FILES = [
    "/root/.hermes/profiles/openclaw/cache/documents/doc_170160809e2e_sin 80.txt",
    "/root/.hermes/profiles/openclaw/cache/documents/doc_dd744c63f78c_SIN50.txt",
]
RPC = "https://rpc-gel.inkonchain.com"
OUT = "/root/squeek/ink_balances.json"


def bal(addr, t=12):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "eth_getBalance", "params": [addr, "latest"]})
    r = subprocess.run(["curl", "-sS", "-m", str(t), "-X", "POST", "-H", "Content-Type: application/json",
                        "-d", body, RPC], capture_output=True, text=True).stdout
    try:
        j = json.loads(r)
        if j.get("result"):
            return int(j["result"], 16) / 1e18
    except Exception:
        pass
    return None


def main():
    seen, wallets = set(), []
    for f in FILES:
        raw = open(f, encoding="utf-8", errors="ignore").read()
        for k in re.findall(r"0x[a-fA-F0-9]{64}", raw):
            if k.lower() in seen:
                continue
            seen.add(k.lower())
            try:
                a = Account.from_key(k).address
                wallets.append((a, f.split("/")[-1][:12]))
            except Exception:
                pass
    print(f"  wallet: {len(wallets)}", flush=True)
    hits = []

    def work(w):
        a, src = w
        return (a, src, bal(a))

    with ThreadPoolExecutor(max_workers=16) as ex:
        for a, src, v in ex.map(work, wallets):
            if v and v > 0:
                hits.append({"address": a, "source": src, "balance": v})
                print(f"  💰 {a[:14]}… {v:.8f} ETH (ink) · {src}", flush=True)

    json.dump(hits, open(OUT, "w"), indent=1)
    print(f"\n  SELESAI: {len(hits)} wallet ada saldo di INK", flush=True)
    if hits:
        print(f"  total: {sum(h['balance'] for h in hits):.8f} ETH", flush=True)


if __name__ == "__main__":
    main()
