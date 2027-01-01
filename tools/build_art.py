#!/usr/bin/env python3
"""Build the illustrated celestial profile assets with Python's standard library."""
from pathlib import Path
import math, random, html, shutil, subprocess, sys, json, textwrap

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / ".readme"
OUT.mkdir(exist_ok=True)

PALETTES = {
  "night": dict(paper="#121726",paper2="#20263a",ink="#f3e9d3",soft="#aeb8d0",gold="#d4b172",gold2="#725b43",line="#4b536d",planet="#263b5a",shade="#17233a",mist="#303e60",land="#151c30"),
  "day": dict(paper="#f4ecda",paper2="#e4d5b7",ink="#30293d",soft="#5d5d71",gold="#9b6a31",gold2="#b7a078",line="#b1a17e",planet="#72859e",shade="#465975",mist="#e4d7bd",land="#b8a88a"),
}

def star(x,y,r,fill,opacity=1):
    return f'<path d="M{x} {y-r} Q{x+r*.18:.2f} {y-r*.18:.2f} {x+r:.2f} {y} Q{x+r*.18:.2f} {y+r*.18:.2f} {x} {y+r} Q{x-r*.18:.2f} {y+r*.18:.2f} {x-r:.2f} {y} Q{x-r*.18:.2f} {y-r*.18:.2f} {x} {y-r}Z" fill="{fill}" opacity="{opacity}"/>'

def txt(x,y,s,size,c,weight=400,italic=False,spacing=0,anchor="start",family="Cormorant Garamond, Georgia, Times New Roman, serif"):
    return f'<text x="{x}" y="{y}" fill="{c}" font-family="{family}" font-weight="{weight}" font-style="{"italic" if italic else "normal"}" font-size="{size}" letter-spacing="{spacing}" text-anchor="{anchor}">{html.escape(s)}</text>'

def corner(x,y,sx,sy,c):
    return f'<g transform="translate({x} {y}) scale({sx} {sy})" stroke="{c}" fill="none" stroke-width="1"><path d="M0 42V0H42M7 31V7H31M0 50Q12 36 24 36Q36 24 50 0"/><path d="M9 9l7 7-7 7-7-7z" fill="{c}" stroke="none"/><circle cx="32" cy="32" r="2.8" fill="{c}" stroke="none"/></g>'

def wrap(w,h,body,title,desc):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title desc"><title id="title">{html.escape(title)}</title><desc id="desc">{html.escape(desc)}</desc>{body}</svg>\n'

def hero(c,theme):
    paper,paper2,ink,soft,gold,gold2,line,planet,shade,mist,land=[c[k] for k in ("paper","paper2","ink","soft","gold","gold2","line","planet","shade","mist","land")]
    # The illustration is an original astrolabe: separately arranged engraved rings, orbital paths,
    # star charts and a planet with restrained hatch lines. No sampled imagery or external assets.
    body=f'''<defs>
    <radialGradient id="sky" cx=".72" cy=".42" r=".75"><stop offset="0" stop-color="{paper2}"/><stop offset="1" stop-color="{paper}"/></radialGradient>
    <radialGradient id="globe" cx=".25" cy=".20" r=".9"><stop offset="0" stop-color="{planet}"/><stop offset="1" stop-color="{shade}"/></radialGradient>
    <clipPath id="orbclip"><circle cx="754" cy="184" r="85"/></clipPath>
    <clipPath id="frame"><rect x="1" y="1" width="998" height="350" rx="5"/></clipPath>
    </defs><rect width="1000" height="352" rx="5" fill="url(#sky)"/>
    <g clip-path="url(#frame)">'''
    r=random.Random(29)
    # Small irregular speckles imply a printed star atlas rather than a modern interface.
    for i in range(210):
        x=r.uniform(18,985); y=r.uniform(15,336)
        if x<500 and r.random()>.27: continue
        rad=r.choice([.35,.45,.65,.9,1.25]); col=gold if i%4==0 else soft
        body+=f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rad}" fill="{col}" opacity="{r.uniform(.13,.52):.2f}"/>'
    # Low, uneven horizon makes the composition feel like an atlas illustration.
    body+=f'<path d="M0 352V331L43 318 83 340 119 328 153 347 210 337 241 347 288 330 324 340 359 328 400 344 457 320 498 339 542 314 578 332 600 306 638 331 671 319 716 340 755 322 817 300 856 334 892 317 933 336 966 320 1000 329V352Z" fill="{land}" opacity=".68"/>'
    # Outer rings: thin lines and etched azimuth ticks.
    body+=f'<g fill="none" stroke="{gold2}" opacity=".85"><circle cx="754" cy="184" r="147" stroke-width="1"/><circle cx="754" cy="184" r="137" stroke-width=".7"/><circle cx="754" cy="184" r="123" stroke-width=".7" stroke-dasharray="2 6"/><circle cx="754" cy="184" r="106" stroke-width=".75"/></g>'
    for i in range(72):
        a=2*math.pi*i/72; outer=147
        inner=137 if i%6==0 else 141 if i%2==0 else 144
        x1=754+inner*math.cos(a); y1=184+inner*math.sin(a)
        x2=754+outer*math.cos(a); y2=184+outer*math.sin(a)
        body+=f'<path d="M{x1:.2f} {y1:.2f}L{x2:.2f} {y2:.2f}" stroke="{gold}" stroke-width="{1 if i%6==0 else .5}" opacity=".72"/>'
    # Latitude and tilted orbits behind the planet.
    body+=f'<g fill="none" stroke="{gold}" opacity=".49"><ellipse cx="754" cy="184" rx="174" ry="57" transform="rotate(-24 754 184)" stroke-width=".9"/><ellipse cx="754" cy="184" rx="156" ry="45" transform="rotate(32 754 184)" stroke-width=".8"/><path d="M754 30v308M600 184h308" stroke-dasharray="1 5" stroke-width=".65"/></g>'
    # The ink globe and the etched bands, all clipped to its disc.
    body+=f'<circle cx="754" cy="184" r="86" fill="url(#globe)" stroke="{gold}" stroke-width="1.3"/>'
    body+=f'<g clip-path="url(#orbclip)" stroke="{gold}" fill="none" opacity=".56">'
    for i in range(19):
        y=103+i*9
        body+=f'<path d="M664 {y} C 708 {y-26}, 777 {y+22}, 845 {y-12}" stroke-width="{.48 if i%4 else .82}"/>'
    for i in range(10):
        x=686+i*15
        body+=f'<path d="M{x} 99 Q{x+42} 178 {x-4} 270" stroke="{soft}" opacity=".38" stroke-width=".6"/>'
    body+='</g>'
    # Crescent shadow, then the crossing front orbit. The little dots sit on their actual orbital paths.
    body+=f'<path d="M799 111 A85 85 0 0 1 797 257 A72 78 0 0 0 799 111 Z" fill="{shade}" opacity=".83"/>'
    body+=f'<g transform="rotate(-24 754 184)" fill="none" stroke="{gold}"><path d="M580 184 A174 57 0 0 0 928 184" stroke-width="1.65"/><path d="M589 184 A165 49 0 0 0 919 184" stroke-width=".65" opacity=".7"/></g>'
    body+=f'<circle cx="898" cy="119" r="6.5" fill="{paper}" stroke="{gold}" stroke-width="1.1"/><circle cx="630" cy="241" r="4.7" fill="{gold}" stroke="{paper}" stroke-width="1.1"/>'
    # A small moon and a genuinely irregular star constellation.
    body+=f'<path d="M584 78a15 15 0 1 1 19 21a12 12 0 0 0 -19 -21z" fill="{gold}" opacity=".86"/>'
    pts=[(576,56),(615,74),(650,44),(702,55),(727,32),(791,52)]
    body+=f'<path d="M{" L".join(f"{x} {y}" for x,y in pts)}" fill="none" stroke="{line}" stroke-width=".85" opacity=".9"/>'
    for x,y in pts: body+=star(x,y,3.1,gold,.9)
    for x,y,rr in [(588,152,8),(909,59,10),(937,247,7),(620,300,6),(873,310,6),(684,86,4),(949,156,3),(600,126,3),(816,40,3)]:
        body+=star(x,y,rr,gold,.95)
    # Compass rose and astrolabe cardinal marks are decorative, not fake measurements.
    for x,y,rr in [(754,36,7),(754,332,7),(605,184,5),(903,184,5)]:
        body+=star(x,y,rr,gold)
    body+=f'<g transform="translate(920 287)" stroke="{gold}" fill="none" opacity=".8"><circle r="19" stroke-width=".65"/><path d="M0 -26V26M-26 0H26" stroke-width=".65"/><path d="M0 -23L4 -4L23 0L4 4L0 23L-4 4L-23 0L-4 -4Z" fill="{gold}" stroke="none"/><circle r="3.2" fill="{paper}" stroke="none"/></g>'
    # Left-side content: minimal and grounded. No corporate branding or forced tagline.
    body+=f'<path d="M48 78H101" stroke="{gold}" stroke-width="1.15"/>'+star(113,78,5,gold)+f'<path d="M125 78H175" stroke="{gold}" stroke-width="1.15"/>'
    body+=txt(47,115,"MSpider3",25,gold,400,True,1.2)
    body+=txt(44,188,"Mehul Golecha",69,ink,700)
    body+=txt(48,229,"AI, Linux & things I make",28,ink,400,True)
    body+=f'<path d="M48 255H486" stroke="{gold2}" stroke-width=".9"/>'+star(487,255,3.4,gold)
    body+=txt(48,287,"PYTHON  /  RUST  /  OPEN SOURCE",12,soft,600,False,2.1,family="Liberation Sans,Arial,sans-serif")
    body+='</g>'
    body+=f'<rect x="9" y="9" width="982" height="334" rx="3" fill="none" stroke="{gold2}" stroke-width="1"/><rect x="16" y="16" width="968" height="320" rx="1" fill="none" stroke="{gold}" stroke-width=".7" opacity=".8"/>'
    body+=''.join(corner(x,y,sx,sy,gold) for x,y,sx,sy in [(16,16,1,1),(984,16,-1,1),(16,336,1,-1),(984,336,-1,-1)])
    return wrap(1000,352,body,"Mehul Golecha · MSpider3","A hand-drawn celestial astrolabe frames the text: AI, Linux and things I make. Python, Rust, open source.")

def heading(c,name,sigil):
    ink,gold,line=(c[k] for k in ("ink","gold","line"))
    # Deliberately sparse decorative section heading, readable at GitHub's normal width.
    body=f'<g stroke="{gold}" fill="none" stroke-width="1"><circle cx="27" cy="28" r="15"/><circle cx="27" cy="28" r="20" stroke="{line}" stroke-dasharray="1.5 4.5"/></g>'
    if sigil=="moon":
      body+=f'<path d="M32 15 A13 13 0 1 0 32 41 A15 15 0 0 1 32 15Z" fill="{gold}"/>'
    elif sigil=="star":
      body+=star(27,28,12,gold)
    elif sigil=="orbit":
      body+=f'<circle cx="27" cy="28" r="7" stroke="{gold}" fill="none"/><ellipse cx="27" cy="28" rx="17" ry="6" transform="rotate(-35 27 28)" fill="none" stroke="{gold}"/><circle cx="39" cy="19" r="2" fill="{gold}"/>'
    elif sigil=="compass":
      body+=f'<path d="M27 15l5 8 8 5-8 5-5 8-5-8-8-5 8-5z" fill="{gold}"/><circle cx="27" cy="28" r="3" fill="{c["paper"]}"/>'
    body+=txt(58,37,name,35,ink,700)
    # Line starts after the actual title's reserved area, not across the words.
    start={"About me":228,"Things I've built":310,"What I'm exploring":356,"My Linux setup":303}[name]
    body+=f'<path d="M{start} 27H975" stroke="{line}" stroke-width="1"/><path d="M{start} 30H975" stroke="{gold}" stroke-width=".5" opacity=".6"/>'+star(985,28,7,gold)
    return wrap(1000,56,body,name,name)

def footer(c):
    body=f'<path d="M32 21H465M535 21H968" stroke="{c["line"]}" stroke-width=".9"/><path d="M32 24H465M535 24H968" stroke="{c["gold"]}" stroke-width=".45"/><g fill="none" stroke="{c["gold"]}"><circle cx="500" cy="22" r="13"/><ellipse cx="500" cy="22" rx="26" ry="8" transform="rotate(-20 500 22)"/></g>'+star(500,22,9,c["gold"])
    return wrap(1000,44,body,"Celestial divider","")



def toolkit(c):
    """A small, non-ranked map of the tools used in my public projects."""
    paper,ink,soft,gold,edge,line=(c[k] for k in ("paper","ink","soft","gold","gold2","line"))
    body=f'<rect x="1" y="1" width="998" height="274" rx="5" fill="{paper}" stroke="{edge}"/><rect x="10" y="10" width="980" height="256" rx="2" fill="none" stroke="{edge}" stroke-width=".65"/>'
    # Three constellations branch from the two languages used across my work.
    body+=f'<g fill="none" stroke="{edge}" stroke-width="1"><path d="M185 97L257 97 285 65H316M185 139H258L285 137H316M185 181L257 181 285 209H316"/><circle cx="143" cy="139" r="70" stroke-dasharray="2 6"/><circle cx="143" cy="139" r="60"/></g>'
    body+=star(143,75,5,gold)+star(143,203,5,gold)
    body+=txt(143,130,"Python",30,ink,700,anchor="middle")+txt(143,163,"Rust",30,ink,700,anchor="middle")
    body+=txt(143,239,"CORE LANGUAGES",10,soft,600,spacing=1.1,anchor="middle",family="Arial,Helvetica,sans-serif")
    # All text is actual technology (not ratings or inflated proficiency percentages).
    for y,label,values in [
        (65,"AI & ML",["PyTorch","ONNX Runtime","Whisper","OpenCV","RAG"]),
        (137,"Linux systems",["Wayland","systemd","PAM","D-Bus","evdev/uinput"]),
        (209,"Backend & engineering",["FastAPI","SQLite","Git","profiling","testing"]),
    ]:
        body+=star(325,y,10,gold)+txt(349,y-7,label,25,ink,700)
        body+=txt(349,y+18," · ".join(values),18,soft,400,family="Arial,Helvetica,sans-serif")
        body+=f'<path d="M349 {y+30}H959" stroke="{line}" stroke-width=".6" opacity=".8"/>'
    return wrap(1000,276,body,"Technology constellation","Core languages: Python and Rust. AI and ML: PyTorch, ONNX Runtime, Whisper, OpenCV and RAG. Linux systems: Wayland, systemd, PAM, D-Bus, evdev/uinput. Backend and engineering: FastAPI, SQLite, Git, profiling and testing.")


def lines(value, width=78):
    return textwrap.wrap(value, width=width, break_long_words=False, break_on_hyphens=False)


def panel_frame(c,h):
    paper,edge,gold=(c[k] for k in ("paper","gold2","gold"))
    return (f'<rect x="1" y="1" width="998" height="{h-2}" rx="5" fill="{paper}" stroke="{edge}"/>'
            f'<rect x="10" y="10" width="980" height="{h-20}" rx="2" fill="none" stroke="{edge}" stroke-width=".65"/>'
            f'<path d="M18 38V18H38 M962 18H982V38 M18 {h-38}V{h-18}H38 M962 {h-18}H982V{h-38}" fill="none" stroke="{gold}" stroke-width="1.2"/>')


def about_panel(c,content):
    ink,soft,gold,line=(c[k] for k in ("ink","soft","gold","line"))
    body_lines=[lines(p,77) for p in content]
    h=43+sum(len(p)*30+19 for p in body_lines)+16
    body=panel_frame(c,h)
    # A subtle gutter of orbital ink and paragraph marks, like a manuscript margin.
    body+=f'<g fill="none" stroke="{line}" stroke-width=".85"><path d="M49 45V{h-45}"/><circle cx="49" cy="45" r="10"/><circle cx="49" cy="{h-45}" r="10"/></g>'
    body+=star(49,45,7,gold)+star(49,h-45,7,gold)
    y=49
    for idx,paragraph in enumerate(body_lines):
        if idx:
            body+=f'<path d="M77 {y-26}h40" stroke="{gold}" stroke-width=".7"/>'+star(124,y-26,3,gold)
            y+=2
        for row in paragraph:
            body+=txt(77,y,row,22,ink,400,family="Arial,Helvetica,sans-serif")
            y+=30
        y+=19
    return wrap(1000,h,body,"About me"," ".join(content))


def project_sigil(c,key,x,y):
    gold,line,planet=(c[k] for k in ("gold","line","planet"))
    s=f'<g transform="translate({x} {y})" fill="none" stroke="{gold}" stroke-width="1.2"><circle r="20"/><circle r="25" stroke="{line}" stroke-dasharray="1.5 4"/></g>'
    if key=="ai-ml":
        # Five points of a small connected star chart, not a corporate icon.
        pts=[(-12,-7),(-3,10),(7,-12),(13,5),(1,0)]
        s+=f'<g transform="translate({x} {y})" stroke="{gold}" fill="none" stroke-width=".9"><path d="M-12 -7L1 0 7 -12M1 0L-3 10M1 0L13 5"/></g>'
        for a,b in pts: s+=star(x+a,y+b,3.2,gold)
    elif key=="linux-apps":
        s+=f'<g transform="translate({x} {y})" fill="none" stroke="{gold}"><circle r="8" fill="{planet}"/><ellipse rx="19" ry="7" transform="rotate(-35)"/><circle cx="15" cy="-10" r="2" fill="{gold}"/></g>'
    else:
        s+=f'<path d="M{x+4} {y-13} A14 14 0 1 0 {x+4} {y+13} A16 16 0 0 1 {x+4} {y-13}Z" fill="{gold}"/>'+star(x+10,y-5,5,gold)
    return s


def project_panel(c,group):
    ink,soft,gold,line,edge=(c[k] for k in ("ink","soft","gold","line","gold2"))
    layouts=[(p,lines(p["description"],82)) for p in group["projects"]]
    heights=[52+len(d)*28+14 for _,d in layouts]
    h=94+sum(heights)+8
    body=panel_frame(c,h)
    body+=project_sigil(c,group["key"],49,45)
    body+=txt(90,56,group["title"],39,ink,700)
    body+=f'<path d="M27 83H968" stroke="{edge}" stroke-width=".8"/><path d="M27 86H968" stroke="{gold}" stroke-width=".45" opacity=".7"/>'
    # Individual entries share a margin and a single constellation line instead of cards.
    nodes=[]
    y=122
    for i,(project,desc) in enumerate(layouts):
        nodes.append((49,y-9))
        body+=txt(76,y,project["name"],30,gold,700)
        y+=29
        for row in desc:
            body+=txt(76,y,row,21,ink,400,family="Arial,Helvetica,sans-serif")
            y+=28
        if i<len(layouts)-1:
            body+=f'<path d="M76 {y+2}H954" stroke="{line}" stroke-width=".7" opacity=".8"/>'
        y+=37
    body+=f'<path d="M49 {nodes[0][1]}V{nodes[-1][1]}" fill="none" stroke="{edge}" stroke-width="1"/>'
    for x,y in nodes:
        body+=f'<circle cx="{x}" cy="{y}" r="9" fill="{c["paper"]}" stroke="{edge}" stroke-width=".8"/>'+star(x,y,6,gold)
    desc="; ".join(p["name"]+" — "+p["description"] for p,_ in layouts)
    return wrap(1000,h,body,group["title"],desc)


def picture(key,alt):
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset=".readme/{key}-night.svg">'
            f'<source media="(prefers-color-scheme: light)" srcset=".readme/{key}-day.svg">'
            f'<img src=".readme/{key}-night.svg" width="100%" alt="{html.escape(alt,quote=True)}"></picture>')


def sync_profile_readme(content):
    """Update only the marked SVG sections and their accessible native-text fallback."""
    p=ROOT/"README.md"
    original=p.read_text(encoding="utf8")
    start="<!-- profile-panels:start -->"
    end="<!-- profile-panels:end -->"
    if original.count(start)!=1 or original.count(end)!=1:
        raise SystemExit("README profile-panel markers are missing or ambiguous")
    pre,remainder=original.split(start,1)
    _,post=remainder.split(end,1)
    a=content["about"]
    chunks=[f'<h2>{picture("about","About me")}</h2>',picture("about-panel"," ".join(a)),
            f'<h2>{picture("projects","Things I’ve built")}</h2>']
    for g in content["groups"]:
        label=g["title"]+": "+"; ".join(p["name"]+" — "+p["description"] for p in g["projects"])
        chunks.append(picture(g["key"]+"-panel",label))
        chunks.append(" · ".join(f'[{p["name"]}]({p["url"]})' for p in g["projects"]))
    chunks.append("[See all my repositories →](https://github.com/MSpider3?tab=repositories)")
    fallback=["<details>","<summary>Read the plain-text version</summary>","","### About me","",*sum(([p,""] for p in a),[])]
    for g in content["groups"]:
        fallback.extend(["### "+g["title"],""])
        fallback.extend(f'- **[{p["name"]}]({p["url"]})** — {p["description"]}' for p in g["projects"])
        fallback.append("")
    fallback.append("</details>")
    chunks.append("\n".join(fallback))
    p.write_text(pre+start+"\n\n"+"\n\n".join(chunks)+"\n\n"+end+post,encoding="utf8")



PROFILE = json.loads((OUT/"profile-content.json").read_text(encoding="utf8"))

for mode,c in PALETTES.items():
    (OUT/f"header-{mode}.svg").write_text(hero(c,mode),encoding="utf-8")
    for id,name,sigil in [("about","About me","moon"),("projects","Things I've built","star"),("interests","What I'm exploring","orbit"),("desktop","My Linux setup","compass")]:
      (OUT/f"{id}-{mode}.svg").write_text(heading(c,name,sigil),encoding="utf-8")
    (OUT/f"divider-{mode}.svg").write_text(footer(c),encoding="utf-8")
    (OUT/f"toolkit-{mode}.svg").write_text(toolkit(c),encoding="utf-8")
    (OUT/f"about-panel-{mode}.svg").write_text(about_panel(c,PROFILE["about"]),encoding="utf-8")
    for group in PROFILE["groups"]:
        (OUT/f"{group['key']}-panel-{mode}.svg").write_text(project_panel(c,group),encoding="utf-8")

# Optional: convert typography into vector outlines so the artwork looks the same
# even on machines without Cormorant Garamond. Requires Inkscape and the font.
# The content panels retain editable text and use system font fallbacks.
if "--outline" in sys.argv:
    if not shutil.which("inkscape"):
        raise SystemExit("Inkscape is required for --outline")
    for f in OUT.glob("*.svg"):
        if f.name.startswith("commit-clock-") or "-panel-" in f.name or "<text " not in f.read_text():
            continue
        dest=f.with_suffix(".outline.svg")
        subprocess.run(["inkscape",str(f),"--export-text-to-path","--export-plain-svg",f"--export-filename={dest}"],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        dest.replace(f)

if "--update-readme" in sys.argv:
    sync_profile_readme(PROFILE)
