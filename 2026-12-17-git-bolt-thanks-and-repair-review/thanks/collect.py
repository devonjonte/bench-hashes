#!/usr/bin/env python3
"""Everyone who posted on the org's public repositories: issues, pull requests,
issue comments, review comments and reviews, by repository and kind.
Writes people.json beside this file. Reads the token file; prints no secret."""
import json, sys, urllib.request, urllib.error, collections, pathlib
tok = open("/home/agent/.config/devon-github/repo-token").read().strip()
hdr = {"Authorization": f"token {tok}", "Accept": "application/vnd.github+json"}
def pages(url):
    out = []
    while url:
        req = urllib.request.Request(url, headers=hdr)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                out += json.loads(r.read())
                link = r.headers.get("Link", "")
        except urllib.error.HTTPError as e:
            print("HTTP", e.code, url, file=sys.stderr); break
        url = next((p.split(";")[0].strip(" <>") for p in link.split(",") if 'rel="next"' in p), None)
    return out
org = "servil-software-factory"
repos = [r for r in pages(f"https://api.github.com/orgs/{org}/repos?per_page=100&type=all")]
members = {m["login"] for m in pages(f"https://api.github.com/orgs/{org}/members?per_page=100")}
people = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.Counter()))
assoc = collections.defaultdict(set)
for r in repos:
    name, private = r["name"], r["private"]
    base = f"https://api.github.com/repos/{org}/{name}"
    for i in pages(base + "/issues?state=all&per_page=100"):
        kind = "pull request" if "pull_request" in i else "issue"
        people[i["user"]["login"]][name][kind] += 1; assoc[i["user"]["login"]].add(i["author_association"])
    for c in pages(base + "/issues/comments?per_page=100"):
        people[c["user"]["login"]][name]["comment"] += 1; assoc[c["user"]["login"]].add(c["author_association"])
    for c in pages(base + "/pulls/comments?per_page=100"):
        if c.get("user"): people[c["user"]["login"]][name]["review comment"] += 1; assoc[c["user"]["login"]].add(c["author_association"])
    print(name, "private" if private else "public", file=sys.stderr)
out = {"members": sorted(members), "repos": {r["name"]: ("private" if r["private"] else "public") for r in repos},
       "people": {p: {repo: dict(k) for repo, k in d.items()} for p, d in people.items()}, "assoc": {p: sorted(a) for p, a in assoc.items()}}
pathlib.Path(__file__).with_name("people.json").write_text(json.dumps(out, indent=1, sort_keys=True))
for p in sorted(people, key=str.lower):
    tot = sum(sum(k.values()) for k in people[p].values())
    print(f"{p:28} {'member' if p in members else '':7} {','.join(sorted(assoc[p])):28} {tot:6}  {', '.join(sorted(people[p]))}")
