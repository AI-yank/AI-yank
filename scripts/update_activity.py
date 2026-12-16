"""Update public GitHub metrics and research project stars."""
import json, os, urllib.request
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
def render(values, date):
    for mode in ("dark", "light"):
        b,e,s,a = ("#0d1611","#263c2e","#91a99b","#39d353") if mode=="dark" else ("#f6fbf6","#c7dfca","#536f5b","#1a7f37")
        lines = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 152" width="960" height="152" role="img" aria-label="Public GitHub statistics">', f'<rect x="1" y="1" width="958" height="150" rx="14" fill="{b}" stroke="{e}"/>']
        step = 232
        for i,(label,value) in enumerate(values):
            x=30+step*i
            lines.extend([f'<text x="{x}" y="37" font-family="sans-serif" font-size="14" fill="{s}">{escape(label)}</text>', f'<text x="{x}" y="89" font-family="sans-serif" font-size="41" font-weight="600" fill="{a}">{escape(str(value))}</text>'])
            if i < len(values)-1:
                lines.append(f'<path d="M{x+205} 25V102" stroke="{e}"/>')
        lines.extend([f'<text x="30" y="126" font-family="sans-serif" font-size="12" fill="{s}">{escape(date)}</text>', '</svg>'])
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
        render([("Followers",67),("Following",81),("Public repos","—"),("Stars earned","—")],"Preview · totals populate on first refresh · Stars earned = owned public repositories (including forks)")
        update_projects({slug:last for slug,_,_,last in PROJECTS})
    else:
        u = request(f"/users/{USER}")
        repos = list(all_owned_public_repos())
        stars = sum(r["stargazers_count"] for r in repos)
        counts = {slug:request(f"/repos/{slug}")["stargazers_count"] for slug,_,_,_ in PROJECTS}
        render([("Followers",u["followers"]),("Following",u["following"]),("Public repos",u["public_repos"]),("Stars earned",f"{stars:,}")],"Updated "+datetime.now(timezone.utc).strftime("%Y-%m-%d")+" UTC · Stars earned = all owned public repositories")
        update_projects(counts)
if __name__ == "__main__":
    main()
