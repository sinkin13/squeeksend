#!/usr/bin/env python3
"""Sweep hub (0x1bE94D…) ke 0x4B2A…3d05 di Robinhood + Ethereum."""
import json, subprocess, time
from eth_account import Account
from eth_utils import to_checksum_address

DEST = "0x4B2AA823F0aab91e7a4f63B2ba37B5fddeaA3d05"
CHAINS = {
    "robinhood": ("https://rpc.mainnet.chain.robinhood.com", 4663),
    "ethereum": ("https://ethereum-rpc.publicnode.com", 1),
}

d = json.load(open("/root/parley/farm_wallets.json"))
ws = d if isinstance(d, list) else (d.get("wallets") or list(d.values()))
hub = next(x for x in ws if isinstance(x, dict)
           and (x.get("address") or "").lower() == "0x1be94d757c2783fac0f7846390fa43a6e79dc6ae")
KEN = hub["private_key"]
ACCT = Account.from_key(KEN)
FROM = ACCT.address


def rpc(url, m, p, t=30):
    b = json.dumps({"jsonrpc": "2.0", "id": 1, "method": m, "params": p})
    for _ in range(3):
        r = subprocess.run(["curl", "-sS", "-m", str(t), "-X", "POST", "-H", "Content-Type: application/json",
                            "-d", b, url], capture_output=True, text=True).stdout
        try:
            j = json.loads(r)
            if "result" in j or "error" in j:
                return j
        except Exception:
            time.sleep(2)
    return {}


def sweep(name, url, cid):
    bal = int(rpc(url, "eth_getBalance", [FROM, "latest"]).get("result", "0x0"), 16)
    if bal == 0:
        print(f"  {name}: saldo 0 ✗", flush=True)
        return
    # biaya gas: transfer native = 21000
    gp = int(rpc(url, "eth_gasPrice", []).get("result", "0x0"), 16)
    cost = 21000 * gp
    if bal <= cost:
        print(f"  {name}: saldo {bal/1e18:.8f} ≤ gas {cost/1e18:.8f} ✗ skip", flush=True)
        return
    val = bal - cost - int(0.0000001 * 1e18)   # sisakan sedikit buffer
    if val <= 0:
        print(f"  {name}: ngga cukup ✗", flush=True)
        return
    n = int(rpc(url, "eth_getTransactionCount", [FROM, "pending"]).get("result", "0x0"), 16)
    tx = {"to": to_checksum_address(DEST), "value": val, "gas": 21000,
          "gasPrice": gp, "nonce": n, "chainId": cid}
    s = ACCT.sign_transaction(tx)
    raw = s.raw_transaction.hex() if hasattr(s, "raw_transaction") else s.rawTransaction.hex()
    if not raw.startswith("0x"):
        raw = "0x" + raw
    r = rpc(url, "eth_sendRawTransaction", [raw])
    if r.get("error"):
        print(f"  {name}: ❌ {str(r['error'].get('message',''))[:70]}", flush=True)
        return
    h = r["result"]
    print(f"  {name}: ✅ kirim {val/1e18:.8f} · tx {h[:22]}…", flush=True)
    for _ in range(20):
        time.sleep(3)
        rc = rpc(url, "eth_getTransactionReceipt", [h]).get("result")
        if rc and rc.get("status") == "0x1":
            print(f"    → mined ✓ block {int(rc['blockNumber'],16)}", flush=True)
            return
        if rc and rc.get("status") != "0x1":
            print("    → ❌ reverted", flush=True)
            return
    print("    → ⏳ belum mined", flush=True)


print(f"  from: {FROM} → {DEST}", flush=True)
for name, (url, cid) in CHAINS.items():
    sweep(name, url, cid)
