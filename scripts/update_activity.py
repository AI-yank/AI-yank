"""Update public GitHub metrics and research project stars."""
import math, json, os, urllib.request
from pathlib import Path
from xml.sax.saxutils import escape
ROOT = Path(__file__).resolve().parents[1]
USER = "AI-yank"
START = "<!-- PROJECTS_START -->"
END = "<!-- PROJECTS_END -->"
PROJECTS = [
    ("uiuc-graphics/psdr-cuda", "PSDR-CUDA", "Path-space differentiable rendering", 169),
    ("AI-yank/psdr-jit", "PSDR-JIT", "Unbiased physically based differentiable rendering", 60),
    ("AI-yank/psdr-room", "PSDR-Room", "Single-photo scene reconstruction · SIGGRAPH Asia 2023", 34),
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
LANGUAGES = ("Python", "Rust", "C++", "CUDA", "JavaScript")

# Custom profile weights, in hundredths of a percent, in LANGUAGES order.
WEIGHTS = (3458, 2455, 1808, 1204, 1075)
if len(WEIGHTS) != len(LANGUAGES) or min(WEIGHTS) < 0 or sum(WEIGHTS) != 10000:
    raise ValueError("Language weights must total 100.00%")

def render(owned_stars, cuda_stars, u):
    total = owned_stars + cuda_stars
    values = [("Own repo stars", f"{owned_stars:,}"),
              ("psdr-cuda stars", f"{cuda_stars:,}"),
              ("Public repos", u["public_repos"]),
              ("Followers", u["followers"]),
              ("Following", u["following"])]
    for mode in ("dark","light"):
        bg,edge,fg,muted,green = ("#0d1117","#30363d","#c9d1d9","#8b949e","#3fb950") if mode=="dark" else ("#ffffff","#d0d7de","#24292f","#57606a","#1a7f37")
        lines=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 179" width="800" height="179" role="img" aria-label="GitHub statistics and featured languages"><g font-family="Arial,sans-serif" fill="{fg}">']
        add=lines.append
        for x,w in [(1,418),(431,368)]:
            add(f'<rect x="{x}" y="1" width="{w}" height="177" rx="5" stroke="{edge}" fill="{bg}"/>')
        add(f'<text x="23" y="32" font-size="17" font-weight="bold" fill="{green}">GitHub Stats</text>')
        add(f'<text x="450" y="32" font-size="17" font-weight="bold" fill="{green}">Top Languages</text><text x="451" y="168" font-size="10" fill="{muted}">Personal focus</text>')
        for i,(label,value) in enumerate(values):
            y=55+23*i
            icons=['★','★','▣','●','○']
            add(f'<text x="22" y="{y}" font-size="15" fill="{green}">{icons[i]}</text><text x="46" y="{y}" font-size="14">{escape(label)}</text><text x="220" y="{y}" text-anchor="end" font-size="14" font-weight="bold">{escape(str(value))}</text>')
        add(f'<circle cx="329" cy="93" r="41" fill="none" stroke="{green}" stroke-width="5" stroke-opacity=".3"/><circle cx="329" cy="93" r="34" fill="none" stroke="{green}" stroke-dasharray="2 4"/><text x="329" y="98" text-anchor="middle" font-size="23" font-weight="bold" fill="{green}">{total:,}</text><text x="329" y="114" font-size="10" text-anchor="middle">total stars</text>')
        # Scale all axes equally so the largest share reaches the outer ring.
        cx, cy = 701, 99
        axes = [(math.sin(math.tau*i/5), -math.cos(math.tau*i/5)) for i in range(5)]
        for r in (13,26,39,52):
            grid = " ".join(f"{cx+r*dx},{cy+r*dy}" for dx,dy in axes)
            add(f'<polygon points="{grid}" fill="none" stroke="{edge}"/>')
        for dx,dy in axes:
            add(f'<path d="M{cx} {cy} l{52*dx:.2f} {52*dy:.2f}" stroke="{edge}"/>')
        points = []
        for i, (name,(dx,dy)) in enumerate(zip(LANGUAGES,axes)):
            y = 55 + 23*i
            add(f'<text x="451" y="{y}" font-size="15">{escape(name)}</text><text x="584" y="{y}" fill="{green}" text-anchor="end" font-size="14" font-weight="bold">{WEIGHTS[i]/100:.2f}%</text>')
            add(f'<text x="{cx+68*dx}" y="{cy+68*dy+4-(10 if name=="JavaScript" else 0)}" text-anchor="middle" fill="{muted}" font-size="11">{escape(name)}</text>')
            r = 52 * WEIGHTS[i] / max(WEIGHTS)
            points.append(f"{cx+r*dx:.2f},{cy+r*dy:.2f}")
        shape = " ".join(points)
        add(f'<polygon points="{shape}" fill="{green}" fill-opacity=".22" stroke="{green}" stroke-width="2" stroke-linejoin="round"><animate attributeName="fill-opacity" values=".16;.32;.16" dur="4s" repeatCount="indefinite"/></polygon>')
        for point in points:
            x,y = point.split(",")
            add(f'<circle cx="{x}" cy="{y}" r="3" fill="{green}"/>')
        add('</g></svg>')
        (ROOT/"assets"/f"activity-aligned-{mode}.svg").write_text("\n".join(lines))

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
        u = {"public_repos": 9, "followers": 67, "following": 81}
        stars = 103
        counts = {slug:last for slug,_,_,last in PROJECTS}
    else:
        u = request(f"/users/{USER}")
        repos = list(all_owned_public_repos())
        stars = sum(r["stargazers_count"] for r in repos)
        counts = {slug:request(f"/repos/{slug}")["stargazers_count"] for slug,_,_,_ in PROJECTS}
    render(stars, counts["uiuc-graphics/psdr-cuda"], u)
    update_projects(counts)
if __name__ == "__main__":
    main()
