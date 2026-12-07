"""Check that each Zuzu video has a public direct link that serves the real file.

For every zuzu/videos/*.mp4 this finds the commit it was last changed in, builds a raw.githubusercontent.com link
and a jsDelivr link that both name that commit (so the file behind them never changes), downloads each one and
compares it with the file in the checkout. Results go to zuzu/links.json.
"""
import hashlib, json, pathlib, subprocess, time, urllib.error, urllib.request

REPO = "lelbot/kids-shorts-media"
ROOT = pathlib.Path(__file__).resolve().parents[2]
UA = "Mozilla/5.0 (compatible; zuzu-link-check)"


def fetch(url, tries=4):
    last = {"url": url, "status": 0, "content_type": "", "bytes": 0, "sha256": "", "error": ""}
    for _ in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
                body = r.read()
                return {"url": url, "status": r.status, "content_type": r.headers.get("Content-Type", ""),
                        "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(), "error": ""}
        except urllib.error.HTTPError as e:
            last = {"url": url, "status": e.code, "content_type": e.headers.get("Content-Type", ""), "bytes": 0, "sha256": "", "error": ""}
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last = {"url": url, "status": 0, "content_type": "", "bytes": 0, "sha256": "", "error": str(e)}
        time.sleep(5)
    return last


def main():
    path = ROOT / "zuzu" / "links.json"
    old = json.loads(path.read_text()) if path.exists() else {}
    out = {}
    for mp4 in sorted((ROOT / "zuzu" / "videos").glob("*.mp4")):
        rel = mp4.relative_to(ROOT).as_posix()
        sha = subprocess.run(["git", "log", "-1", "--format=%H", "--", rel], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        prev = old.get(mp4.name)
        if prev and prev.get("commit") == sha and prev.get("ok"):
            out[mp4.name] = prev
            continue
        data = mp4.read_bytes()
        mine = hashlib.sha256(data).hexdigest()
        checks = []
        for kind, url in (("jsdelivr", f"https://cdn.jsdelivr.net/gh/{REPO}@{sha}/{rel}"),
                          ("raw", f"https://raw.githubusercontent.com/{REPO}/{sha}/{rel}")):
            c = fetch(url)
            c["kind"] = kind
            c["same_file"] = bool(c["sha256"]) and c["sha256"] == mine and c["bytes"] == len(data)
            c["video_content_type"] = c["content_type"].lower().startswith("video/")
            checks.append(c)
            print(f"{mp4.name}: {kind} status={c['status']} type={c['content_type'] or '-'} bytes={c['bytes']} same_file={c['same_file']}")
        good = [c for c in checks if c["status"] == 200 and c["same_file"]]
        best = next((c for c in good if c["video_content_type"]), good[0] if good else None)
        out[mp4.name] = {"commit": sha, "ok": bool(best), "url": best["url"] if best else "",
                         "alternate_url": next((c["url"] for c in good if best and c["url"] != best["url"]), ""),
                         "bytes": len(data), "sha256": mine, "checks": checks}
    path.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
