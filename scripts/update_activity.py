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
    import math
    ranked=sorted((languages or {}).items(),key=lambda item:-item[1])[:4]
    total=sum((languages or {}).values()) or 1
    for mode in ("dark","light"):
        bg,edge,fg,muted,green = ("#0d1117","#30363d","#c9d1d9","#8b949e","#3fb950") if mode=="dark" else ("#ffffff","#d0d7de","#24292f","#57606a","#1a7f37")
        lines=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 179" width="800" height="179" role="img" aria-label="GitHub statistics and languages by code bytes"><g font-family="Arial,sans-serif" fill="{fg}">']
        add=lines.append
        for x,w in [(1,418),(431,368)]:
            add(f'<rect x="{x}" y="1" width="{w}" height="177" rx="5" stroke="{edge}" fill="{bg}"/>')
        add(f'<text x="23" y="32" font-size="17" font-weight="bold" fill="{green}">Kai Yan’s GitHub Stats</text>')
        add(f'<text x="450" y="32" font-size="17" font-weight="bold" fill="{green}">Top Languages</text>')
        for i,(label,value) in enumerate(values):
            y=63+28*i
            icons=['★','▣','●','○']
            add(f'<text x="22" y="{y}" font-size="15" fill="{green}">{icons[i]}</text><text x="46" y="{y}" font-size="14">{escape(label)}</text><text x="220" y="{y}" text-anchor="end" font-size="14" font-weight="bold">{escape(str(value))}</text>')
        add(f'<circle cx="329" cy="93" r="41" fill="none" stroke="{green}" stroke-width="5" stroke-opacity=".3"/><circle cx="329" cy="93" r="34" fill="none" stroke="{green}" stroke-dasharray="2 4"/><text x="329" y="98" text-anchor="middle" font-size="23" font-weight="bold" fill="{green}">{values[0][1]}</text><text x="329" y="114" font-size="10" text-anchor="middle">stars</text>')
        def diamond(radii):
            return ' '.join(f'{707+math.sin(i*math.pi/2)*r:.2f},{98-math.cos(i*math.pi/2)*r:.2f}' for i,r in enumerate(radii))
        for radius in [13,26,39,52]:
            add(f'<polygon points="{diamond([radius]*4)}" fill="none" stroke="{edge}"/>')
        add(f'<path d="M655 98h104M707 46v104" stroke="{edge}"/>')
        rs=[0]*4
        for i,(name,count) in enumerate(ranked):
            pct=100*count/total
            rs[i]=52*count/max(1,ranked[0][1])
            y=63+28*i
            add(f'<text x="451" y="{y}" font-size="13">{escape(name)}</text><text x="631" y="{y}" text-anchor="end" font-size="13" fill="{green}">{pct:.1f}%</text>')
            add(f'<text x="{707+math.sin(i*math.pi/2)*65}" y="{102-math.cos(i*math.pi/2)*62}" text-anchor="middle" font-size="10" fill="{muted}">{escape(dict([("Jupyter Notebook","Jup"),("Python","Py")]).get(name,name[:5]))}</text>')
        add(f'<polygon points="{diamond(rs)}" fill="{green}" fill-opacity=".27" stroke="{green}" stroke-width="2"/></g></svg>')
        (ROOT/"assets"/f"activity-{mode}.svg").write_text("\n".join(lines))

def update_projects(counts):
    path = ROOT/"README.md"
    text = path.read_text()
    before, sep, tail = text.partition(START)
    if not sep or END not in tail:
        raise ValueError("Project table markers not found")
    _, _, after = tail.partition(END)
    rows = ["| Organization / Project | Stars | Description |", "| :--- | ---: | :--- |"]
    for slug, name, desc, _ in PROJECTS:
        rows.append(f"| [**{slug}**](https://github.com/{slug}) | ⭐ {counts[slug]:,} | {desc} |")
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
