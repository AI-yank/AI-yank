"""Update public GitHub metrics and research project stars."""
import json, os, urllib.request
from collections import Counter
from pathlib import Path
from datetime import datetime, timezone
from xml.sax.saxutils import escape
ROOT = Path(__file__).resolve().parents[1]
USER = "AI-yank"
START = "<!-- PROJECTS_START -->"
END = "<!-- PROJECTS_END -->"
PROJECTS = [
    ("uiuc-graphics/psdr-cuda", "PSDR-CUDA", "Path-space differentiable rendering", 169),
    ("AI-yank/psdr-jit", "PSDR-JIT", "Unbiased physically based differentiable rendering", 60),
    ("AI-yank/psdr-room", "PSDR-Room", "Single-photo scene reconstruction · SIGGRAPH Asia 2023", 34),
    ("AI-yank/Diff-Variance", "Diff-Variance", "Variance-aware differentiable rendering · SIGGRAPH Asia 2024", 7),
]
def request(path):
    h = {"Accept": "application/vnd.github+json", "User-Agent": "AI-yank-profile"}
    if os.getenv("GITHUB_TOKEN"):
        h["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request("https://api.github.com" + path, headers=h), timeout=20) as f:
        return json.load(f)
def all_owned_public_repos():
    page = 1
    while True:
        repos = request(f"/users/{USER}/repos?type=owner&per_page=100&page={page}")
        if not isinstance(repos, list):
            raise ValueError("Unexpected API response")
        yield from (r for r in repos if not r["private"] and r["owner"]["login"].lower() == USER.lower())
        if len(repos) < 100:
            break
        page += 1
def language_totals(repos):
    totals = Counter()
    for repo in repos:
        if repo.get("fork") or repo["name"].lower() == USER.lower():
            continue
        data = request(f"/repos/{repo['full_name']}/languages")
        if isinstance(data, dict):
            totals.update({k: v for k, v in data.items() if isinstance(v, int) and v > 0})
    return totals

def render(values, date, languages=None):
    languages = languages or {}
    for mode in ("dark", "light"):
        b,e,t,s,a = ("#0d1117","#30363d","#e6edf3","#8b949e","#3fb950") if mode=="dark" else ("#ffffff","#d0d7de","#24292f","#57606a","#1a7f37")
        lines = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 210" width="960" height="210" role="img" aria-label="GitHub stats and top languages">',
                 f'<rect x="1" y="1" width="468" height="208" rx="12" fill="{b}" stroke="{e}"/>',
                 f'<rect x="481" y="1" width="478" height="208" rx="12" fill="{b}" stroke="{e}"/>',
                 f'<text x="24" y="32" font-family="sans-serif" font-size="19" font-weight="700" fill="{a}">GitHub Stats</text>',
                 f'<text x="505" y="32" font-family="sans-serif" font-size="19" font-weight="700" fill="{a}">Top Languages</text>']
        for i,(label,value) in enumerate(values):
            y=62+i*30
            lines.extend([f'<text x="25" y="{y}" font-family="sans-serif" font-size="15" fill="{t}">{escape(label)}</text>',f'<text x="445" y="{y}" text-anchor="end" font-family="sans-serif" font-size="17" font-weight="700" fill="{a}">{escape(str(value))}</text>'])
        lines.append(f'<text x="25" y="190" font-family="sans-serif" font-size="10" fill="{s}">{escape(date)}</text>')
        ranked=sorted(languages.items(), key=lambda p:(-p[1],p[0]))[:4]
        total=sum(languages.values())
        palette=[a,"#2ea043","#56d364","#8b949e"]
        if total:
            for i,(name,amount) in enumerate(ranked):
                y=60+i*32
                p=100*amount/total
                lines.extend([f'<text x="505" y="{y}" font-family="sans-serif" font-size="14" fill="{t}">{escape(name)}</text>',
                              f'<text x="935" y="{y}" font-family="sans-serif" font-size="14" fill="{t}" text-anchor="end">{p:.1f}%</text>',
                              f'<rect x="505" y="{y+7}" width="430" height="5" rx="2.5" fill="{e}"/>',
                              f'<rect x="505" y="{y+7}" width="{430*p/100:.2f}" height="5" rx="2.5" fill="{palette[i]}"/>'])
        else:
            lines.append(f'<text x="505" y="86" font-family="sans-serif" font-size="14" fill="{s}">Awaiting first refresh</text>')
        lines.extend([f'<text x="505" y="190" font-family="sans-serif" font-size="10" fill="{s}">Public non-fork repositories · by code bytes</text>','</svg>'])
        (ROOT/"assets"/f"activity-{mode}.svg").write_text("\n".join(lines))

def update_projects(counts):
    path = ROOT/"README.md"
    text = path.read_text()
    before, sep, tail = text.partition(START)
    if not sep or END not in tail:
        raise ValueError("Project table markers not found")
    _, _, after = tail.partition(END)
    rows = ["| Project | Stars | Research |", "| :--- | ---: | :--- |"]
    for slug, name, desc, _ in PROJECTS:
        rows.append(f"| [**{name}**](https://github.com/{slug}) | ⭐ {counts[slug]:,} | {desc} |")
    updated = before + START + "\n" + "\n".join(rows) + "\n" + END + after
    path.write_text(updated)
def main():
    if os.getenv("PROFILE_PREVIEW") == "1":
        render([("Stars earned",103),("Public repos",9),("Followers",67),("Following",81)],"Updated 2026-12-16 UTC · owned public repos")
        update_projects({slug:last for slug,_,_,last in PROJECTS})
    else:
        u = request(f"/users/{USER}")
        repos = list(all_owned_public_repos())
        stars = sum(r["stargazers_count"] for r in repos)
        counts = {slug:request(f"/repos/{slug}")["stargazers_count"] for slug,_,_,_ in PROJECTS}
        render([("Stars earned",f"{stars:,}"),("Public repos",u["public_repos"]),("Followers",u["followers"]),("Following",u["following"])],"Updated "+datetime.now(timezone.utc).strftime("%Y-%m-%d")+" UTC · owned public repos", language_totals(repos))
        update_projects(counts)
if __name__ == "__main__":
    main()
