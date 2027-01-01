#!/usr/bin/env python3
"""Cek semua wallet kita di FOOME allocation checker (Robinhood Chain)."""
import json, subprocess, time, sys

API = "https://www.foome.foundation/api/reserve"
OUT = "/root/squeek/foome_results.json"


def check(addr, timeout=70):
    body = json.dumps({"address": addr.lower()})
    for _ in range(2):
        r = subprocess.run(["curl", "-sS", "-m", str(timeout), "-X", "POST", API,
                            "-H", "Content-Type: application/json", "-d", body],
                           capture_output=True, text=True).stdout
        try:
            d = json.loads(r)
            if "status" in d:
                return d
        except Exception:
            pass
        time.sleep(3)
    return None


def main():
    addrs = []
    seen = set()

    def add(a, label=""):
        a = (a or "").strip().lower()
        if a.startswith("0x") and len(a) == 42 and a not in seen:
            seen.add(a)
            addrs.append({"address": a, "label": label})

    # wallet utama
    add("0xED0bd8279d3277aDa42E31E24a2A1Cf30fc47585", "W1")
    add("0x7eAd9af597a1eAd6013B1bA5647E29799c9E2c8F", "W2")
    add("0x1bE94D757c2783fAc0F7846390FA43a6e79dC6ae", "hub")
    add("0x4B2AA823F0aab91e7a4f63B2ba37B5fddeaA3d05", "sinkin-main")

    # kumpulan wallet
    for path, key in [
        ("/root/parley/fresh200_wallets.json", "label"),
        ("/root/parley/farm_wallets.json", "label"),
        ("/root/parley/elysium100_wallets.json", "label"),
        ("/root/babies/wallets.json", "label"),
    ]:
        try:
            data = json.load(open(path))
            if isinstance(data, dict):
                data = data.get("wallets") or list(data.values())
            for w in data:
                if isinstance(w, dict):
                    add(w.get("address") or w.get("addresses"), w.get(key) or path.split("/")[-1])
        except Exception:
            pass

    print(f"  total wallet dicek: {len(addrs)}", flush=True)
    results = []
    hits = 0
    for i, w in enumerate(addrs, 1):
        d = check(w["address"])
        if d is None:
            continue
        row = {
            "label": w["label"], "address": w["address"],
            "status": d.get("status"),
            "volumeUsd": int(d.get("volumeUsdCents") or 0) / 100,
            "transactions": d.get("transactions", 0),
            "allocation": d.get("allocation", 0),
        }
        results.append(row)
        if row["status"] == "allocated":
            hits += 1
            print(f"  ✅ {i}/{len(addrs)} {row['label']} {row['address'][:10]}… vol ${row['volumeUsd']:.2f} alloc {row['allocation']}", flush=True)
        if i % 25 == 0:
            print(f"  … {i}/{len(addrs)} selesai · {hits} eligible", flush=True)
        time.sleep(0.7)

    total_vol = sum(r["volumeUsd"] for r in results if r["status"] == "allocated")
    total_alloc = sum(float(r["allocation"] or 0) for r in results if r["status"] == "allocated")
    json.dump({"results": results, "totalVolumeUsd": total_vol, "totalAllocation": total_alloc,
               "eligible": hits, "checked": len(results)},
              open(OUT, "w"), indent=1)
    print(f"\n  SELESAI: {hits} eligible dari {len(results)} wallet", flush=True)
    print(f"  TOTAL volume: ${total_vol:,.2f} · TOTAL allocation: {total_alloc:,.2f}", flush=True)
    print(f"  ✅ saved: {OUT}", flush=True)


if __name__ == "__main__":
    main()
