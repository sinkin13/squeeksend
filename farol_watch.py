#!/usr/bin/env python3
"""FAROL mint — tunggu buka, ambil MCP URL, list tools."""
import json, re, subprocess, sys, time


def get(url, t=25):
    r = subprocess.run(["curl", "-sSL", "-m", str(t), url], capture_output=True, text=True)
    return r.stdout


def api_edition():
    try:
        return json.loads(get("https://farol.ink/api/edition"))
    except Exception:
        return None


def find_mcp():
    html = get("https://farol.ink/")
    # cari url mcp di html/js
    for pat in [r'https://[a-z0-9.\-]+/mcp[a-z0-9/_\-]*', r'[a-z0-9.\-]+\.farol\.ink/mcp[a-z0-9/_\-]*',
                r'/api/mcp[a-z0-9/_\-]*', r'mcp[A-Za-z]*\s*[:=]\s*"(https?://[^"]+)"']:
        m = re.findall(pat, html)
        if m:
            return m[0]
    # coba js
    for j in re.findall(r'src="([^"]+\.js[^"]*)"', html):
        js = get("https://farol.ink" + (j if j.startswith("/") else "/" + j))
        for pat in [r'https://[a-z0-9.\-]+/mcp[a-z0-9/_\-]*', r'mcp[A-Za-z]*\s*[:=]\s*"(https?://[^"]+)"']:
            m = re.findall(pat, js)
            if m:
                return m[0]
    return None


def main():
    print("  menunggu FAROL buka…", flush=True)
    for i in range(200):
        e = api_edition()
        if not e:
            time.sleep(5)
            continue
        li = int(e.get("launchIn") or 0)
        if li <= 0:
            print(f"  🎉 BUKA ✓ printed={e.get('printed')}/{e.get('total')} price={e.get('price')}", flush=True)
            break
        if i % 6 == 0:
            print(f"  … launchIn {li}s ({li//60}m{li%60}s)", flush=True)
        time.sleep(10)
    else:
        print("  ❌ timeout menunggu buka", flush=True)
        return

    url = find_mcp()
    print(f"  MCP URL: {url or 'TIDAK KETEMU ✗'}", flush=True)
    if url:
        # coba tools/list
        payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
        r = subprocess.run(["curl", "-sS", "-m", "25", "-X", "POST", url,
                            "-H", "Content-Type: application/json", "-H", "Accept: application/json, text/event-stream",
                            "-d", payload], capture_output=True, text=True)
        print("  --- tools/list:", flush=True)
        print("  ", (r.stdout or r.stderr)[:1500], flush=True)


if __name__ == "__main__":
    main()
