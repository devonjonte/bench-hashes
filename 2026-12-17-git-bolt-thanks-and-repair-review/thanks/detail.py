#!/usr/bin/env python3
"""What each person outside the team posted: titles and links; plus the sources
collect.py leaves out: pull-request reviews, commit authors and co-authors,
discussions, and (off GitHub) Hacker News. Writes detail.txt beside this file."""
import json, re, sys, urllib.request, urllib.error, collections, pathlib
tok = open("/home/agent/.config/devon-github/repo-token").read().strip()
hdr = {"Authorization": f"token {tok}", "Accept": "application/vnd.github+json"}
def pages(url, cap=40):
    out = []
    while url and cap:
        cap -= 1
        for attempt in range(4):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=hdr), timeout=60) as r:
                    page = json.loads(r.read()); link = r.headers.get("Link", "")
                break
            except urllib.error.HTTPError as e:
                print("HTTP", e.code, url, file=sys.stderr); return out
            except Exception as e:  # a dropped connection: read the page again
                print("retry", attempt, type(e).__name__, url, file=sys.stderr)
        else:
            raise SystemExit(f"cannot read {url}")
        out += page
        url = next((p.split(";")[0].strip(" <>") for p in link.split(",") if 'rel="next"' in p), None)
    return out
here = pathlib.Path(__file__).parent
d = json.load(open(here / "people.json"))
team = {"devonjonte", "johnservil", "jasonhadler25", "samshackleton-tech", "zooko", "zookoatshieldedlabs", "github-actions[bot]", "web-flow", "dependabot[bot]"}
org = "servil-software-factory"
out = []
public = [r for r, v in d["repos"].items() if v == "public"]
ext = collections.defaultdict(list)
for repo in public:
    base = f"https://api.github.com/repos/{org}/{repo}"
    for i in pages(base + "/issues?state=all&per_page=100"):
        u = i["user"]["login"]
        if u not in team:
            ext[u].append(f"{repo} #{i['number']} [{'PR' if 'pull_request' in i else 'issue'}, {i['state']}] {i['title'][:90]}")
        if "pull_request" in i and i["user"]["login"] in team and repo in ("git-bolt", "BLAKE3", "git-bolt-app", "jj-bolt", "bench-hashes"):
            continue
    for c in pages(base + "/issues/comments?per_page=100"):
        u = c["user"]["login"]
        if u not in team:
            ext[u].append(f"{repo} comment {c['html_url'].split('/')[-1]}: {c['body'][:110]!r}")
    # commit authors and co-authors on the default branch
    for c in pages(base + "/commits?per_page=100", cap=60):
        a = (c.get("author") or {}).get("login")
        if a and a not in team: ext[a].append(f"{repo} commit {c['sha'][:8]} {c['commit']['message'].splitlines()[0][:70]}")
        for m in re.findall(r"Co-authored-by: ([^<\n]+)<([^>\n]+)>", c["commit"]["message"]):
            name = m[0].strip()
            if not any(t in (name + m[1]).lower() for t in ("devon", "servil", "hadler", "shackleton", "zooko", "noreply@anthropic", "claude", "codex", "openai", "gemini", "copilot")):
                ext["(co-author) " + name + " <" + m[1] + ">"].append(f"{repo} commit {c['sha'][:8]}")
for u in sorted(ext, key=str.lower):
    out.append(f"\n=== {u} ({len(ext[u])})")
    out += ["   " + x for x in ext[u][:14]]
(here / "detail.txt").write_text("\n".join(out) + "\n")
print("\n".join(out))
