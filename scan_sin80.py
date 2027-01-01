#!/usr/bin/env python3
"""Cek saldo 80 wallet dari file sin 80.txt di banyak chain."""
import json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from eth_account import Account

SRC = "/root/.hermes/profiles/openclaw/cache/documents/doc_170160809e2e_sin 80.txt"
OUT = "/root/squeek/sin80_balances.json"

CHAINS = {
    "ethereum": ("https://ethereum-rpc.publicnode.com", "ETH"),
    "base": ("https://base-rpc.publicnode.com", "ETH"),
    "arbitrum": ("https://arbitrum-one-rpc.publicnode.com", "ETH"),
    "bsc": ("https://bsc-rpc.publicnode.com", "BNB"),
    "hyperevm": ("https://rpc.hyperliquid.xyz/evm", "HYPE"),
    "elysium": ("https://rpc.asphodelhq.com/", "HYPE"),
    "robinhood": ("https://rpc.mainnet.chain.robinhood.com", "ETH"),
    "optimism": ("https://optimism-rpc.publicnode.com", "ETH"),
    "polygon": ("https://polygon-bor-rpc.publicnode.com", "POL"),
    "sepolia": ("https://ethereum-sepolia-rpc.publicnode.com", "ETH"),
}


def bal(rpc, addr, t=12):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "eth_getBalance", "params": [addr, "latest"]})
    r = subprocess.run(["curl", "-sS", "-m", str(t), "-X", "POST", "-H", "Content-Type: application/json",
                        "-d", body, rpc], capture_output=True, text=True).stdout
    try:
        j = json.loads(r)
        if j.get("result"):
            return int(j["result"], 16) / 1e18
    except Exception:
        pass
    return None


def main():
    raw = open(SRC, encoding="utf-8", errors="ignore").read()
    keys = re.findall(r"0x[a-fA-F0-9]{64}", raw)
    seen, wallets = set(), []
    for k in keys:
        if k.lower() in seen:
            continue
        seen.add(k.lower())
        try:
            acct = Account.from_key(k)
            wallets.append({"address": acct.address, "key_index": len(wallets) + 1})
        except Exception:
            pass
    print(f"  wallet unik: {len(wallets)}", flush=True)

    jobs = [(w, name) for w in wallets for name in CHAINS]
    print(f"  checks: {len(jobs)}", flush=True)

    hits = []

    def work(job):
        w, name = job
        rpc, sym = CHAINS[name]
        return (w, name, sym, bal(rpc, w["address"]))

    done = 0
    with ThreadPoolExecutor(max_workers=20) as ex:
        for w, name, sym, v in ex.map(work, jobs):
            done += 1
            if v and v > 0:
                hits.append({"address": w["address"], "key_index": w["key_index"],
                             "chain": name, "symbol": sym, "balance": v})
                print(f"  💰 #{w['key_index']:>2} {w['address'][:12]}… {v:.8f} {sym} on {name}", flush=True)
            if done % 150 == 0:
                print(f"  … {done}/{len(jobs)} · {len(hits)} berisi", flush=True)

    json.dump(hits, open(OUT, "w"), indent=1)
    print(f"\n  SELESAI: {len(hits)} saldo > 0", flush=True)

    from collections import defaultdict
    agg = defaultdict(lambda: [0, 0.0])
    for h in hits:
        agg[h["chain"]][0] += 1
        agg[h["chain"]][1] += h["balance"]
    for c, (n, t) in sorted(agg.items(), key=lambda x: -x[1][1]):
        print(f"    {c:10} {n:3} wallet · total {t:.8f}", flush=True)

    # wallet yang punya saldo (unik)
    addrs = {}
    for h in hits:
        addrs.setdefault(h["address"], []).append(h)
    print(f"\n  wallet dengan saldo: {len(addrs)}", flush=True)


if __name__ == "__main__":
    main()
