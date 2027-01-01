#!/usr/bin/env python3
"""Cek saldo native semua wallet kita di banyak chain."""
import json, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

CHAINS = {
    "ethereum": ("https://ethereum-rpc.publicnode.com", "ETH", 18),
    "base": ("https://base-rpc.publicnode.com", "ETH", 18),
    "arbitrum": ("https://arbitrum-one-rpc.publicnode.com", "ETH", 18),
    "bsc": ("https://bsc-rpc.publicnode.com", "BNB", 18),
    "hyperevm": ("https://rpc.hyperliquid.xyz/evm", "HYPE", 18),
    "elysium": ("https://rpc.asphodelhq.com/", "HYPE", 18),
    "robinhood": ("https://rpc.mainnet.chain.robinhood.com", "ETH", 18),
    "sepolia": ("https://ethereum-sepolia-rpc.publicnode.com", "ETH", 18),
    "optimism": ("https://optimism-rpc.publicnode.com", "ETH", 18),
    "polygon": ("https://polygon-bor-rpc.publicnode.com", "POL", 18),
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


def load_wallets():
    out, seen = [], set()

    def add(a, lbl):
        a = (a or "").strip()
        if not (a.startswith("0x") and len(a) == 42):
            return
        k = a.lower()
        if k in seen:
            return
        seen.add(k)
        out.append({"label": lbl, "address": a})

    for path, lbl_default in [
        ("/root/parley/fresh200_wallets.json", "fresh"),
        ("/root/parley/farm_wallets.json", "farm"),
        ("/root/parley/elysium100_wallets.json", "elys"),
        ("/root/babies/wallets.json", "baby"),
    ]:
        try:
            data = json.load(open(path))
            if isinstance(data, dict):
                data = data.get("wallets") or list(data.values())
            for w in data:
                if isinstance(w, dict):
                    add(w.get("address") or w.get("addresses"), w.get("label") or lbl_default)
        except Exception:
            pass

    add("0xED0bd8279d3277aDa42E31E24a2A1Cf30fc47585", "W1")
    add("0x7eAd9af597a1eAd6013B1bA5647E29799c9E2c8F", "W2")
    add("0x1bE94D757c2783fAc0F7846390FA43a6e79dC6ae", "hub")
    add("0x4B2AA823F0aab91e7a4f63B2ba37B5fddeaA3d05", "sinkin-main")
    try:
        d = json.load(open("/root/squeek/DEPLOYER-ARENA.json"))
        add(d.get("address"), "deployer-arena")
    except Exception:
        pass
    try:
        d = json.load(open("/root/parley/WALLET-SHADES-67.json"))
        add(d.get("address"), "shades-67")
    except Exception:
        pass
    return out


def main():
    wallets = load_wallets()
    print(f"  wallets: {len(wallets)}", flush=True)
    hits = []
    jobs = [(w, name) for w in wallets for name in CHAINS]
    print(f"  checks: {len(jobs):,} (bisa lama…)", flush=True)

    def work(job):
        w, name = job
        rpc, sym, _ = CHAINS[name]
        v = bal(rpc, w["address"])
        return (w, name, sym, v)

    done = 0
    with ThreadPoolExecutor(max_workers=24) as ex:
        for w, name, sym, v in ex.map(work, jobs):
            done += 1
            if v and v > 0:
                hits.append({"label": w["label"], "address": w["address"], "chain": name,
                             "symbol": sym, "balance": v})
                print(f"  💰 {w['label']:16} {w['address'][:12]}… {v:.8f} {sym} on {name}", flush=True)
            if done % 2000 == 0:
                print(f"  … {done:,}/{len(jobs):,} · {len(hits)} berisi", flush=True)

    json.dump(hits, open("/root/squeek/balances.json", "w"), indent=1)
    print(f"\n  SELESAI: {len(hits)} saldo > 0 dari {len(jobs):,} cek", flush=True)
    # ringkasan per chain
    agg = {}
    for h in hits:
        agg.setdefault(h["chain"], []).append(h)
    print("\n  RINGKASAN:")
    for c, rows in sorted(agg.items()):
        tot = sum(r["balance"] for r in rows)
        print(f"    {c:10} {len(rows):4} wallet · total {tot:.6f} {rows[0]['symbol']}", flush=True)


if __name__ == "__main__":
    main()
