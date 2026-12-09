"""Drawings used across the pages: Nasi the chef rice ball, academic-period trays, the food doodle pattern and the wok."""
import base64
from html import escape
from urllib.parse import quote

INK = "#1e1033"
NORI = "#23302a"
PURPLE = "#7c3aed"
BLUSH = "#f9a8d4"
SWEAT = "#60a5fa"
MANGO = "#f59e0b"
MOUTH = "#c2410c"

BODY = (f'<path d="M0 -50 C12 -50 55 25 50 38 C46 50 -46 50 -50 38 C-55 25 -12 -50 0 -50Z" fill="#fff" stroke="{INK}" stroke-width="2.5"/>'
        f'<rect x="-22" y="26" width="44" height="24" rx="3" fill="{NORI}"/>')
HAT = (f'<path d="M-18 -42 C-34 -48 -26 -72 -10 -64 C-6 -80 14 -78 14 -64 C30 -72 36 -48 18 -42Z" fill="#fff" stroke="{INK}" stroke-width="2.5"/>'
       '<rect x="-18" y="-46" width="36" height="9" fill="{band}" stroke="' + INK + '" stroke-width="2.5"/>')
CHEEKS = f'<ellipse cx="-27" cy="15" rx="6" ry="3.5" fill="{BLUSH}"/><ellipse cx="27" cy="15" rx="6" ry="3.5" fill="{BLUSH}"/>'
DOTS = f'<circle cx="-13" cy="4" r="4" fill="{INK}"/><circle cx="13" cy="4" r="4" fill="{INK}"/>'


def _star(x, y, r, colour):
    # Four-pointed sparkle centred on (x, y)
    s = r / 4
    return (f'<polygon transform="translate({x},{y})" points="0,{-r} {s},{-s} {r},0 {s},{s} 0,{r} {-s},{s} {-r},0 {-s},{-s}" '
            f'fill="{colour}"/>')


FACES = {
    # Waving hello: dot eyes and a smile
    "hello": DOTS + CHEEKS + f'<path d="M-6 14 Q0 20 6 14" stroke="{INK}" stroke-width="2.2" fill="none" stroke-linecap="round"/>',
    # A good day: happy closed eyes, open smile and a sparkle
    "happy": CHEEKS + f'<path d="M-19 6 Q-13 -1 -7 6 M7 6 Q13 -1 19 6" stroke="{INK}" stroke-width="2.5" fill="none" stroke-linecap="round"/>'
             f'<path d="M-7 13 Q0 23 7 13Z" fill="{MOUTH}"/>' + _star(-40, -20, 7, MANGO),
    # An ordinary day: dot eyes and a small smile
    "okay": DOTS + f'<path d="M-5 15 Q0 18 5 15" stroke="{INK}" stroke-width="2.2" fill="none" stroke-linecap="round"/>',
    # Food ran out: worried brows, open mouth and a drop of sweat
    "worried": f'<circle cx="-13" cy="5" r="3.5" fill="{INK}"/><circle cx="13" cy="5" r="3.5" fill="{INK}"/>'
               f'<path d="M-20 -4 L-8 -8 M20 -4 L8 -8" stroke="{INK}" stroke-width="2" stroke-linecap="round"/>'
               f'<ellipse cx="0" cy="17" rx="4" ry="3" fill="{INK}"/>'
               f'<path d="M38 -16 C33 -7 33 -2 38 -2 C43 -2 43 -7 38 -16Z" fill="{SWEAT}"/>',
    # Nothing to show yet: asleep
    "sleepy": f'<path d="M-19 4 Q-13 8 -7 4 M7 4 Q13 8 19 4" stroke="{INK}" stroke-width="2.2" fill="none" stroke-linecap="round"/>'
              f'<circle cx="0" cy="15" r="2" fill="{INK}"/><path d="M30 -30 h9 l-9 10 h9" stroke="{PURPLE}" stroke-width="2" fill="none"/>',
    # On a streak: star eyes, open smile and sparkles
    "streak": _star(-13, 4, 8, PURPLE) + _star(13, 4, 8, PURPLE) + f'<path d="M-7 13 Q0 23 7 13Z" fill="{MOUTH}"/>'
              + _star(-40, -10, 6, MANGO),
}
WORDS = {"hello": "saying hello", "happy": "happy", "okay": "calm", "worried": "worried", "sleepy": "asleep", "streak": "excited"}


def nasi(mood="hello", size=96, title=""):
    # Nasi the chef rice ball as an inline drawing; the hat tilts when asleep and gets a purple band on a streak
    mood = mood if mood in FACES else "hello"
    hat = HAT.replace("{band}", PURPLE if mood == "streak" else "#fff")
    if mood == "sleepy":
        hat = f'<g transform="rotate(-14)">{hat}</g>'
    label = f"Nasi the chef, {WORDS[mood]}"
    tip = f"<title>{escape(title or label)}</title>"
    return (f'<svg class="mascot" width="{size}" height="{size * 1.13:.0f}" viewBox="-62 -86 124 140" role="img" '
            f'aria-label="{escape(title or label)}">{tip}<ellipse cx="0" cy="51" rx="38" ry="4" fill="{INK}" opacity=".12"/>'
            f'{BODY}{hat}{FACES[mood]}</svg>')


def nasi_img(mood="hello", size=96):
    # The same drawing as an image, for places where inline drawings are not kept
    svg = nasi(mood, size).replace('class="mascot" ', 'xmlns="http://www.w3.org/2000/svg" ')
    return f'<img class="mascot" alt="Nasi the chef" width="{size}" src="data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}">'


# ---------- Academic-period trays ----------

TRAY_WORDS = {"Teaching": "Teaching weeks: the busiest time", "Mid-Semester Break": "Mid-semester break: quieter",
              "Semester Break": "Semester break: the quietest time"}


def tray(period, size=44):
    # A full tray for teaching weeks, a lighter tray for the mid-semester break and a single bowl for the semester break
    if period == "Semester Break":
        body = (f'<path d="M10 22 H50 C49 34 41 40 30 40 C19 40 11 34 10 22Z" fill="{PURPLE}" stroke="{INK}" stroke-width="2"/>'
                f'<path d="M14 22 C14 12 46 12 46 22Z" fill="#fff" stroke="{INK}" stroke-width="2"/>')
    else:
        dishes = (f'<circle cx="38" cy="22" r="6" fill="{MANGO}" stroke="{INK}" stroke-width="1.6"/>'
                  if period == "Mid-Semester Break" else
                  f'<circle cx="35" cy="20" r="5" fill="{MANGO}" stroke="{INK}" stroke-width="1.6"/>'
                  f'<circle cx="46" cy="25" r="5" fill="#16a34a" stroke="{INK}" stroke-width="1.6"/>'
                  f'<rect x="47" y="11" width="7" height="9" rx="2" fill="{SWEAT}" stroke="{INK}" stroke-width="1.6"/>')
        body = (f'<rect x="3" y="12" width="54" height="26" rx="5" fill="#ede9fe" stroke="{INK}" stroke-width="2"/>'
                f'<path d="M10 30 C10 16 28 16 28 30Z" fill="#fff" stroke="{INK}" stroke-width="1.6"/>{dishes}')
    words = TRAY_WORDS.get(period, period or "")
    return (f'<svg class="tray" width="{size}" height="{size * 0.75:.0f}" viewBox="0 0 60 45" role="img" aria-label="{escape(words)}">'
            f'<title>{escape(words)}</title>{body}</svg>')


# ---------- Food doodle pattern and the rice-grain streak ----------

def doodles(colour="#ddd6fe"):
    # A repeating tile of rice grains, chopsticks, a chilli and a teacup, as a CSS background image
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="140" height="140" fill="none" stroke="{colour}" stroke-width="2" stroke-linecap="round">'
           '<ellipse cx="20" cy="22" rx="5" ry="3" transform="rotate(-30 20 22)"/><ellipse cx="34" cy="16" rx="5" ry="3" transform="rotate(20 34 16)"/>'
           '<path d="M70 12 L104 40 M76 8 L108 34"/>'
           '<path d="M24 84 C30 70 48 70 52 82 C46 78 34 78 24 84Z"/><path d="M52 82 L58 78"/>'
           '<path d="M92 90 H118 V102 C118 110 112 114 105 114 C98 114 92 110 92 102Z"/><path d="M118 94 C126 94 126 104 118 104"/>'
           '<path d="M100 84 C98 80 102 78 100 74 M108 84 C106 80 110 78 108 74"/>'
           '<ellipse cx="40" cy="122" rx="5" ry="3" transform="rotate(35 40 122)"/><ellipse cx="128" cy="62" rx="5" ry="3"/></svg>')
    return f'url("data:image/svg+xml,{quote(svg)}")'


def grains(results, animate=True):
    # Rice grains for recent days, oldest first: purple when there was enough food, coral when food ran out
    out = []
    for i, (date, ran_out) in enumerate(results):
        tip = f"{date:%a %d %b}: " + ("food ran out" if ran_out else "enough food")
        delay = f' style="animation-delay:{i * 0.07:.2f}s"' if animate else ""
        out.append(f'<span class="grain{" out" if ran_out else ""}{" pop" if animate else ""}" title="{escape(tip)}" '
                   f'role="img" aria-label="{escape(tip)}"{delay}></span>')
    return f'<span class="grains">{"".join(out)}</span>'


# ---------- Small food icons for number cards ----------

ICONS = {
    # A clean plate with a sparkle: days with enough food
    "plate": '<circle cx="16" cy="17" r="12" fill="#fff" stroke="#1e1033" stroke-width="2"/><circle cx="16" cy="17" r="7" fill="none" '
             'stroke="#ddd6fe" stroke-width="2"/><path d="M26 4 l1.5 3 3 1.5 -3 1.5 -1.5 3 -1.5 -3 -3 -1.5 3 -1.5z" fill="#f59e0b"/>',
    # A plate with scraps: meals left over
    "scraps": '<circle cx="16" cy="17" r="12" fill="#fff" stroke="#1e1033" stroke-width="2"/><ellipse cx="12" cy="15" rx="3.5" ry="2.2" '
              'fill="#f59e0b" stroke="#1e1033" stroke-width="1.2"/><ellipse cx="19" cy="20" rx="2.5" ry="1.6" fill="#16a34a" '
              'stroke="#1e1033" stroke-width="1.2"/><circle cx="19" cy="13" r="1.6" fill="#fff" stroke="#1e1033" stroke-width="1"/>',
    # An empty pot: days food ran out
    "pot": '<path d="M5 13 H27 V22 C27 27 22 29 16 29 C10 29 5 27 5 22Z" fill="#fff" stroke="#1e1033" stroke-width="2"/>'
           '<rect x="3" y="10" width="26" height="4" rx="2" fill="#e5484d" stroke="#1e1033" stroke-width="1.6"/>'
           '<path d="M12 6 q2 -3 0 -5 M20 6 q2 -3 0 -5" stroke="#a59bc4" stroke-width="1.6" fill="none" stroke-dasharray="2 2"/>',
    # A coin: money lost on leftovers
    "coin": '<circle cx="16" cy="16" r="12" fill="#ffb020" stroke="#1e1033" stroke-width="2"/><text x="16" y="20.5" font-size="10" '
            'font-weight="800" text-anchor="middle" fill="#1e1033" font-family="Inter,sans-serif">RM</text>',
}


def icon(name, size=22):
    # One of the small food icons above, for number cards
    return (f'<svg class="ficon" width="{size}" height="{size}" viewBox="0 0 32 32" aria-hidden="true">{ICONS[name]}</svg>'
            if name in ICONS else "")


def noren(text):
    # A slim noren, the split cloth curtain over a food stall's door, with a bowl and the given text
    bowl = ('<svg width="22" height="18" viewBox="0 0 22 18" aria-hidden="true"><path d="M1 7 H21 C20 13 16 17 11 17 C6 17 2 13 1 7Z" '
            'fill="#fff"/><path d="M5 7 C5 2 17 2 17 7Z" fill="#ddd6fe"/></svg>')
    return f'<div class="noren">{bowl}<span>{escape(text)}</span></div>'


def icon_img(name, size=22):
    # The same icon as an image, for places where inline drawings are not kept
    if name not in ICONS:
        return ""
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 32 32">{ICONS[name]}</svg>'
    return (f'<img class="ficon" alt="" width="{size}" height="{size}" '
            f'src="data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}">')


# ---------- Name-tag icons for card headings ----------

TAGS = {
    # Magnifier: cards that explain why
    "why": '<circle cx="13" cy="13" r="8" fill="#fff" stroke="#1e1033" stroke-width="2.5"/><path d="M19 19 L28 28" stroke="#1e1033" '
           'stroke-width="3.5" stroke-linecap="round"/><path d="M9 12 q4 -4 8 0" stroke="#f59e0b" stroke-width="2" fill="none"/>',
    # Bento box: the days ahead
    "bento": '<rect x="3" y="7" width="26" height="19" rx="3" fill="#fff" stroke="#1e1033" stroke-width="2.2"/><path d="M16 7 V26 M3 16 H16" '
             'stroke="#1e1033" stroke-width="2"/><circle cx="9.5" cy="11.5" r="2.4" fill="#f59e0b"/><ellipse cx="22.5" cy="16.5" rx="4" ry="5" '
             'fill="#16a34a"/><path d="M6 21 h7" stroke="#ddd6fe" stroke-width="3"/>',
    # Service bell: cards where staff type something in
    "bell": '<path d="M5 23 C5 14 27 14 27 23Z" fill="#ffb020" stroke="#1e1033" stroke-width="2.2"/><rect x="3" y="23" width="26" height="4" rx="2" '
            'fill="#fff" stroke="#1e1033" stroke-width="2"/><circle cx="16" cy="11" r="2.4" fill="#1e1033"/>',
    # Burst: things to check
    "burst": '<polygon points="16,2 19.5,10.5 28.5,7.5 23,15 30,20 21,20.5 22,29.5 16,23 10,29.5 11,20.5 2,20 9,15 3.5,7.5 12.5,10.5" '
             'fill="#e5484d" stroke="#1e1033" stroke-width="1.6"/><text x="16" y="21" font-size="11" font-weight="800" text-anchor="middle" '
             'fill="#fff" font-family="Inter,sans-serif">!</text>',
    # Ladle: the controls to adjust
    "ladle": '<path d="M24 3 L14 18" stroke="#1e1033" stroke-width="3" stroke-linecap="round"/><path d="M4 17 C4 27 22 27 22 17Z" fill="#a59bc4" '
             'stroke="#1e1033" stroke-width="2.2"/>',
    # Plate: results and charts of meals
    "plate": ICONS["plate"],
    # Receipt: the table of recorded days
    "receipt": '<path d="M7 3 H25 V29 l-3 -2 -3 2 -3 -2 -3 2 -3 -2 -3 2Z" fill="#fffdf7" stroke="#1e1033" stroke-width="2"/><path d="M11 10 H21 M11 15 H21 '
               'M11 20 H17" stroke="#a59bc4" stroke-width="2"/>',
    # Menu book: how it works
    "book": '<path d="M3 6 Q10 3 16 7 Q22 3 29 6 V26 Q22 23 16 27 Q10 23 3 26Z" fill="#fff" stroke="#1e1033" stroke-width="2.2"/><path d="M16 7 V27" '
            'stroke="#1e1033" stroke-width="2"/><path d="M7 12 h5 M7 16 h5 M20 12 h5 M20 16 h5" stroke="#a59bc4" stroke-width="1.8"/>',
    # Scroll: what happened
    "scroll": '<rect x="6" y="5" width="20" height="22" rx="3" fill="#fff1c9" stroke="#1e1033" stroke-width="2.2"/><path d="M10 11 H22 M10 16 H22 '
              'M10 21 H18" stroke="#a16207" stroke-width="2"/>',
    # Tray: adding days from a file
    "tray": '<rect x="2" y="10" width="28" height="14" rx="4" fill="#ede9fe" stroke="#1e1033" stroke-width="2.2"/><path d="M7 20 C7 13 15 13 15 20Z" '
            'fill="#fff" stroke="#1e1033" stroke-width="1.6"/><circle cx="21" cy="17" r="3" fill="#f59e0b" stroke="#1e1033" stroke-width="1.4"/>',
    # Wok flame: RO1, faster training
    "flame": '<path d="M16 2 C20 8 25 11 23 19 C22 25 18 28 16 28 C12 28 8 25 8 19 C8 14 12 13 12 8 C14 10 15 11 16 2Z" fill="#f97316" '
             'stroke="#1e1033" stroke-width="2"/><path d="M16 14 C19 18 19 23 16 24 C13 23 13 19 16 14Z" fill="#ffd166"/>',
    # Three bowls: RO2, other datasets
    "bowls": '<path d="M1 16 H11 C10 21 8 23 6 23 C4 23 2 21 1 16Z M11 21 H21 C20 26 18 28 16 28 C14 28 12 26 11 21Z M21 16 H31 C30 21 28 23 26 23 '
             'C24 23 22 21 21 16Z" fill="#16a34a" stroke="#1e1033" stroke-width="1.8"/><path d="M3 16 C3 12 9 12 9 16 M13 21 C13 17 19 17 19 21 '
             'M23 16 C23 12 29 12 29 16" fill="#fff" stroke="#1e1033" stroke-width="1.5"/>',
    # Recipe card: RO3, explanations
    "recipe": '<rect x="3" y="5" width="26" height="22" rx="3" fill="#fff" stroke="#1e1033" stroke-width="2.2"/><circle cx="10" cy="12" r="3" '
              'fill="#3b82f6"/><path d="M16 11 H25 M16 15 H25 M7 20 H25" stroke="#93c5fd" stroke-width="2"/>',
}


def tag_url(name):
    # A name-tag icon as a CSS background image
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 32 32">{TAGS[name]}</svg>'
    return f'url("data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}")'
