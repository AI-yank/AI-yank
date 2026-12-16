"""Draw the greeting as a field of animated GitHub contribution cells."""
from pathlib import Path
from random import Random
ROOT = Path(__file__).resolve().parents[1]
glyphs = {
'H':[99]*4+[127]+[99]*5,
'i':[6,6,0,14,6,6,6,6,6,15],
',':[0]*8+[3,3,1,2],
'I':[63]+[12]*8+[63],
"'":[3,3,1,2],
'm':[0]*3+[990]+[819]*6,
'K':[99,102,108,120,112,120,108,102,99,99],
'a':[0]*3+[62,3,63,99,99,103,59],
'Y':[195,195,102,102,60,24,24,24,24,24],
'n':[0]*3+[110,115]+[99]*5,
' ':[0]}
widths=dict(zip("Hi,I'mKaYn ",[7,4,2,6,2,10,7,7,8,7,4]))
greeting="Hi, I'm Kai Yan"
width=sum(widths[c]+1 for c in greeting)-1
for dark in [True,False]:
    rng=Random(14)
    bg,edge,grid,ink,dim,accent,colors=(
        ('#0b120e','#24382b','#16231b','#e6edf3','#8ba698','#39d353',['#26a641','#2ea043','#39d353','#56e36a']) if dark else
        ('#f7fbf8','#caddcf','#e3efe6','#1b3526','#50745f','#1a7f37',['#116329','#1a7f37','#238636','#2da44e']))
    out=[f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 250" width="800" height="250" role="img" aria-label="Hi, I'm Kai Yan">
<defs><radialGradient id="g" cx="70%" cy="48%" r="53%"><stop stop-color="{accent}" stop-opacity=".12"/><stop offset="1" stop-color="{accent}" stop-opacity="0"/></radialGradient>
<pattern id="cells" x="72" y="85" width="6.2" height="6.2" patternUnits="userSpaceOnUse"><rect width="4.7" height="4.7" rx="1.2" fill="{grid}"/></pattern></defs>
<style>
text{{font-family:monospace;font-weight:600;letter-spacing:1px}}
@keyframes gather{{from{{opacity:0;transform:translate(var(--x),var(--y)) scale(.25)}}to{{opacity:1;transform:translate(0,0) scale(1)}}}}
@keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.61}}}}
@keyframes blink{{50%{{opacity:0}}}}
.p{{transform-box:fill-box;transform-origin:center;animation:gather .75s ease-out var(--d) backwards,pulse 3.8s ease-in-out var(--t) infinite}}
.c{{animation:blink 1.2s steps(2,end) infinite}}
@media(prefers-reduced-motion:reduce){{.p,.c{{animation:none}}}}
</style>
<rect x=".5" y=".5" width="799" height="249" rx="16" fill="{bg}" stroke="{edge}"/>
<rect x="1" y="1" width="798" height="248" rx="16" fill="url(#g)"/>
<text x="38" y="34" font-size="13" fill="{ink}">&gt;_ ~/AI-yank</text>
<rect x="148" y="23" width="6" height="13" rx="1" fill="{accent}" class="c"/>
<path d="M38 43h25" stroke="{accent}" stroke-width="2"/>
<text x="761" y="34" text-anchor="end" font-size="11" fill="{dim}">AI × GRAPHICS</text>
<rect x="48" y="61" width="5" height="5" rx="1" fill="{accent}"/>
<text x="59" y="66" font-size="10" fill="{dim}">HELLO, WORLD</text>
<text x="752" y="66" text-anchor="end" font-size="10" fill="{dim}">[ AI-YANK ]</text>
<path d="M56 88V75h13 M731 75h13v13 M56 173v13h13 M731 186h13v-13" fill="none" stroke="{edge}" stroke-width="1.6"/>
<rect x="72" y="85" width="656" height="92" fill="url(#cells)"/>"""]
    col=(106-width)//2
    for char in greeting:
        for row,bits in enumerate(glyphs[char]):
            for j in range(widths[char]):
                if bits & (1<<(widths[char]-1-j)):
                    x=72+6.2*(col+j);y=85+6.2*(row+2)
                    out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="4.7" height="4.7" rx="1.2" fill="{rng.choice(colors)}" class="p" style="--x:{rng.randint(-35,35)}px;--y:{rng.randint(-22,22)}px;--d:{x/1200+rng.random()*.12:.2f}s;--t:{rng.random()*3+1:.2f}s"/>')
        col+=widths[char]+1
    out.append(f'<text x="50" y="219" font-size="12" fill="{ink}">yank.ai</text>')
    for j,c in enumerate([grid]+colors):
        out.append(f'<rect x="{689+j*14}" y="209" width="10" height="10" rx="2" fill="{c}"/>')
    out.append('</svg>')
    (ROOT/'assets'/('banner-dark.svg' if dark else 'banner-light.svg')).write_text('\n'.join(out))
