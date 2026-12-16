"""Generate original animated terminal/pixel banners in GitHub green."""
from pathlib import Path
from random import Random
ROOT=Path(__file__).resolve().parents[1]
K=["10001","10010","10100","11000","10100","10010","10001"]
Y=["10001","10001","01010","00100","00100","00100","00100"]
# An original block-type monogram, with an extra column of spacing.
bitmap=[k+'00'+y for k,y in zip(K,Y)]
for mode in ('dark','light'):
 dark=mode=='dark'
 bg,border,fg,muted,accent,cell,glow,colors=(
 ('#0d1611','#263c2e','#e8f5ea','#91a99b','#39d353','#18271e','#185c30',['#238636','#26a641','#39d353','#56e36a'])
 if dark else ('#f6fbf6','#c7dfca','#173b24','#536f5b','#1a7f37','#e2efe4','#b0e4bd',['#2da44e','#238636','#40b955','#1e8940']))
 rng=Random(82)
 e=[f'''<svg xmlns="http://www.w3.org/2000/svg" width="960" height="278" viewBox="0 0 960 278" role="img" aria-label="Hi, I'm Kai Yan — Research Scientist, AI and Graphics">
 <defs>
  <radialGradient id="halo"><stop stop-color="{glow}" stop-opacity=".55"/><stop offset="1" stop-color="{bg}" stop-opacity="0"/></radialGradient>
  <clipPath id="card"><rect x="1" y="1" width="958" height="276" rx="15"/></clipPath>
 </defs>
 <style>
 .pixel {{ transform-box:fill-box; transform-origin:center; animation:reveal .9s cubic-bezier(.18,.82,.3,1) both, breathe 3.4s ease-in-out infinite; }}
 .spark {{ animation:twinkle 4s ease-in-out infinite; }}
 .caret {{animation:blink 1.15s steps(1,end) infinite}}
 @keyframes reveal {{ 0% {{ opacity:0; transform:translate(var(--dx),var(--dy)) scale(.3); }} 100% {{opacity:1;transform:translate(0,0) scale(1)}} }}
 @keyframes breathe {{0%,100%{{filter:brightness(1)}}50%{{filter:brightness(1.24)}}}}
 @keyframes twinkle {{0%,100%{{opacity:.25}}50%{{opacity:.90}}}}
 @keyframes blink {{0%,50%{{opacity:1}}51%,100%{{opacity:0}}}}
 @media(prefers-reduced-motion:reduce){{.pixel,.spark,.caret{{animation:none!important;}}}}
 </style>
 <rect x="1" y="1" width="958" height="276" rx="15" fill="{bg}" stroke="{border}"/>
 <g clip-path="url(#card)">
 <ellipse cx="738" cy="138" rx="263" ry="185" fill="url(#halo)"/>
 <g fill="{cell}">''']
 for i in range(43):
  for j in range(22):
   x=553+i*9.2;y=30+j*9.2
   e.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="6.6" height="6.6" rx="1.1"/>')
 e.append('</g>')
 # Bold pixel KY monogram, each logical pixel is a 2x2 patch of individually animated cells.
 for row,line in enumerate(bitmap):
  for col,v in enumerate(line):
   if v!='1': continue
   for yy in range(2):
    for xx in range(2):
     x=644+(col*2+xx)*9.2; y=56+(row*2+yy)*9.2
     delay=col*.035+row*.029+rng.random()*.16; dx=rng.uniform(-65,65); dy=rng.uniform(-55,55)
     e.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="6.6" height="6.6" rx="1.2" fill="{rng.choice(colors)}" class="pixel" style="--dx:{dx:.1f}px;--dy:{dy:.1f}px;animation-delay:{delay:.2f}s,{delay+1.1:.2f}s"/>')
 for i in range(46):
  col=rng.randrange(43);row=rng.randrange(22)
  if 10<=col<=34 and 2<=row<=17:continue
  x=553+col*9.2;y=30+row*9.2
  e.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="6.6" height="6.6" rx="1.2" fill="{accent}" class="spark" opacity=".5" style="animation-delay:{rng.random()*4:.2f}s"/>')
 e.append(f'''<g font-family="ui-monospace, SFMono-Regular, Consolas, monospace">
 <text x="49" y="51" font-size="13" font-weight="600" fill="{accent}">❯ whoami</text>
 <text x="47" y="104" font-size="41" font-weight="700" letter-spacing="-2" fill="{fg}">Hi, I'm Kai Yan</text>
 <rect x="390" y="73" width="12" height="31" rx="1" fill="{accent}" class="caret"/>
 <text x="49" y="140" font-size="19" font-weight="600" fill="{accent}">Research Scientist</text>
 <text x="49" y="168" font-size="15" fill="{muted}">Generative AI · World Models</text>
 <text x="49" y="190" font-size="15" fill="{muted}">Differentiable Rendering · Inverse Graphics</text>
 <path d="M49 211H910" stroke="{border}"/>
 <text x="49" y="239" font-size="11.5" font-weight="700" letter-spacing="1" fill="{fg}">BUILDING INTELLIGENT VISUAL WORLDS</text>
 <text x="911" y="239" text-anchor="end" font-size="11" letter-spacing="1" fill="{muted}">RESEARCH / CODE / AI</text>
 </g></g></svg>''')
 (ROOT/'assets'/f'banner-{mode}.svg').write_text('\n'.join(e))
