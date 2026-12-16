"""ThriEVe gear-shifter logo (Kingshift-style H-pattern): 1 3 5 OPD / THRIEVE / 2 4 R rain+snow.
usage: py make_gear_logo.py   -> writes SVGs next to this script.  Pure stdlib."""
import math, os, re
OUT = os.path.dirname(os.path.abspath(__file__))
W, H = 420, 612
BG, WHITE, ORANGE, TEAL = "#717276", "#ffffff", "#f2501e", "#1cb9dc"
ORANGE_PDF = "#ff2b00"

def arc(cx, cy, rx, ry, a0, a1, step=2.0):
    n = max(2, int(abs(a1 - a0) / step) + 1)
    return [(cx + rx*math.cos(math.radians(a0 + (a1-a0)*i/n)), cy + ry*math.sin(math.radians(a0 + (a1-a0)*i/n))) for i in range(n+1)]
def cat(*parts):
    out = []
    for p in parts:
        for q in p:
            if not out or abs(out[-1][0]-q[0]) + abs(out[-1][1]-q[1]) > 1e-6: out.append(q)
    return out
def plen(p): return sum(math.dist(p[i], p[i+1]) for i in range(len(p)-1))

# ---------- inline numerals / R : list of (points, trim_start, trim_end) in local coords ----------
def numeral(ch, Wd=24, Hh=100, b=7.5):
    X0, X1, XM, yt, yb, rx = b, b+Wd, b+Wd/2, b, Hh-b, Wd/2
    S = []
    if ch == "1":
        xs = XM + 5
        S += [([(xs, 0), (xs, Hh)], 1, 1), ([(X0, 26), (xs, 9)], 1, 0)]
    elif ch == "2":
        ry = 18; cy = yt + ry
        S += [(cat(arc(XM, cy, rx, ry, 195, 400), [(X0, yb), (X1, yb)]), 1, 1)]
    elif ch == "3":
        mid = Hh/2; r = (mid - yt)/2
        S += [(cat(arc(XM, yt + r, rx, r, 200, 450), [(XM - 5, mid)]), 1, 1),
              (arc(XM, mid + r, rx, r, 270, 520), 0, 1)]
    elif ch == "4":
        xs = X1 - 3; xl = X0 + 3; yb4 = 68
        S += [([(xs, 0), (xs, Hh)], 1, 1), ([(xs, 8), (xl, yb4), (xs + b, yb4)], 0, 1)]
    elif ch == "5":
        top = 46; cy = (top + yb)/2; ry = (yb - top)/2
        sx, sy = arc(XM, cy, rx, ry, 215, 215)[0]
        S += [([(X1, yt), (sx, yt), (sx, sy)], 1, 0), (arc(XM, cy, rx, ry, 215, 500), 0, 1)]
    elif ch == "R":
        xs = X0 + 1; rb = 11; cb = X1 - rb; ry = 20
        S += [([(xs, 0), (xs, Hh)], 1, 1),
              (cat([(xs, yt), (cb, yt)], arc(cb, yt + ry, rb, ry, 270, 450), [(xs, yt + 2*ry)]), 0, 0),
              ([(cb - 1, yt + 2*ry), (X1, Hh)], 0, 1)]
    return S

# ---------- small solid letters O P D (closed outlines) ----------
def letter(ch, Wd=15, Hh=28, b=2.75):
    """returns [(points, closed)]"""
    X0, X1, yt, yb = b, b+Wd, b, Hh-b
    XM = (X0+X1)/2; ra = Wd/2
    if ch == "O":
        rb = ra*1.15
        return [(cat(arc(XM, yt+rb, ra, rb, 180, 360), arc(XM, yb-rb, ra, rb, 0, 180)), True)]
    rx = Wd*0.6
    if ch == "D":
        ry = (yb-yt)/2*0.45
        return [(cat([(X0, yt), (X1-rx, yt)], arc(X1-rx, yt+ry, rx, ry, 270, 360), arc(X1-rx, yb-ry, rx, ry, 0, 90), [(X0, yb)]), True)]
    if ch == "P":
        pb = yt + (yb-yt)*0.56; ry = (pb-yt)/2
        return [(cat([(X0, yt), (X1-rx, yt)], arc(X1-rx, yt+ry, rx, ry, 270, 450), [(X0, pb)]), True), ([(X0, yt), (X0, yb)], False)]

def pd(p, closed=False):
    return "M" + " L".join("%.2f %.2f" % q for q in p) + (" Z" if closed else "")

GEO = {}   # final geometry, read by export_pdf.py
KAP = 0.5523
def rrect_cmds(x, y, w, h, r):
    k = KAP*r
    return [("M", x+r, y), ("L", x+w-r, y), ("C", x+w-r+k, y, x+w, y+r-k, x+w, y+r), ("L", x+w, y+h-r), ("C", x+w, y+h-r+k, x+w-r+k, y+h, x+w-r, y+h),
            ("L", x+r, y+h), ("C", x+r-k, y+h, x, y+h-r+k, x, y+h-r), ("L", x, y+r), ("C", x, y+r-k, x+r-k, y, x+r, y), ("Z",)]
def rail_cmds(x, y_in, y_out, w):
    """rail with a straight end at y_in (touches the crossbar) and a round end at y_out"""
    r = w/2; k = KAP*r; s = 1 if y_out > y_in else -1; yc = y_out - s*r
    return [("M", x-r, y_in), ("L", x-r, yc), ("C", x-r, yc+s*k, x-k, y_out, x, y_out), ("C", x+k, y_out, x+r, yc+s*k, x+r, yc), ("L", x+r, y_in), ("Z",)]
def cmds_d(c):
    return " ".join(f"{t[0]}" + " ".join("%.2f" % v for v in t[1:]) for t in c)

def build(bg=True):
    cx = W/2
    cols = [cx-150, cx-50, cx+50, cx+150]
    NH = 130; NT = 28; BWID = 12; RL = 70; SH = 28; RH = 105; BOXH = 136; STK = 6; BOXR = 16
    RT = NT + NH + 10                   # top end of the top rails
    BXT = RT + RL; BXB = BXT + BOXH     # crossbar plate (frames the logo)
    NB = BXB + RL + 10                  # bottom glyph row
    BW = 2*150 + BWID + 2*22            # plate width
    sv = []
    if bg: sv.append(f'<rect width="{W}" height="{H}" fill="{BG}"/>')
    plate = rrect_cmds(cx-BW/2, BXT, BW, BOXH, BOXR) + rrect_cmds(cx-BW/2+STK, BXT+STK, BW-2*STK, BOXH-2*STK, BOXR-STK)
    vec = [(plate, "f*")]
    top_len = [RL, RL, RL, RL-SH]; bot_len = [RL, RL, RL-SH, RL-SH]      # OPD / R / symbol rails are shorter (as in base v2)
    for x, tl_, bl_ in zip(cols, top_len, bot_len):
        vec.append((rail_cmds(x, BXT+STK/2, BXT-tl_, BWID), "f")); vec.append((rail_cmds(x, BXB-STK/2, BXB+bl_, BWID), "f"))
    BAR_E = BXB + RL - SH; NBs = NB - SH
    sv.append(f'<g id="gate" fill="{WHITE}"><path fill-rule="evenodd" d="{cmds_d(plate)}"/>' + "".join(f'<path d="{cmds_d(c)}"/>' for c, r_ in vec[1:]) + '</g>')
    GEO.clear(); GEO.update(W=W, H=H, BG=BG, vec=vec, num=[], opd=[])
    # --- numerals: real font outlines (Agency FB Bold) + inline cut made with a mask: outer line / gap / centre line
    import sys; sys.path.insert(0, OUT)
    from ttf_glyphs import glyph_outline, to_path
    FONT = "C:/Windows/Fonts/AGENCYB.TTF"; NH = 130; SXF = 0.82
    t, gp = 2.7, 2.5
    glyphs = []
    def put(ch, x, y, nh=NH):
        cons, upm = glyph_outline(FONT, ch); xs = [p[0] for k in cons for p in k]; ys = [p[1] for k in cons for p in k]
        s = nh / (max(ys) - min(ys)); cxg = (min(xs) + max(xs)) / 2
        fx = lambda gx, gy: ((gx - cxg)*s*SXF + x, y + (max(ys) - gy)*s)
        glyphs.append(to_path(cons, fx)); GEO['num'].append([[fx(px, py) + (on,) for px, py, on in k] for k in cons])
    for x, ch in zip(cols[:3], "135"): put(ch, x, NT)
    for x, ch in zip(cols[:2], "24"): put(ch, x, NB)
    put("R", cols[2], NBs, RH)
    gid = "".join(f'<clipPath id="gc{i}"><path d="{d}"/></clipPath>' for i, d in enumerate(glyphs))
    fills = "".join(f'<path d="{d}"/>' for d in glyphs)
    cut = "".join(f'<path d="{d}"/>' for d in glyphs)
    rim = "".join(f'<g clip-path="url(#gc{i})"><path d="{d}"/></g>' for i, d in enumerate(glyphs))
    sv.append(f'''<defs>{gid}</defs><mask id="inline" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">
<g fill="#fff">{fills}</g>
<g fill="none" stroke="#000" stroke-width="{2*(t+gp)}" stroke-linejoin="miter" stroke-miterlimit="4">{cut}</g>
<g fill="none" stroke="#fff" stroke-width="{2*t}" stroke-linejoin="miter" stroke-miterlimit="4">{rim}</g></mask>
<g id="numerals" fill="{WHITE}" mask="url(#inline)"><rect x="0" y="{NT}" width="{W}" height="{NH}"/><rect x="0" y="{NBs}" width="{W}" height="{NH+SH}"/></g>''')
    x4 = cols[3]
    # OPD: same Agency FB letterforms as the numbers, solid, stacked and centred in the slot
    LH_, GAP_ = 36, 8; y0_ = NT + SH + (NH - (3*LH_ + 2*GAP_))/2; od = []
    for i, ch in enumerate("OPD"):
        cons, upm = glyph_outline(FONT, ch); xs = [p[0] for k in cons for p in k]; ys = [p[1] for k in cons for p in k]
        s_ = LH_ / (max(ys) - min(ys)); cx_ = (min(xs) + max(xs)) / 2; yy = y0_ + i*(LH_ + GAP_)
        fo = lambda gx, gy: ((gx - cx_)*s_*SXF + x4, yy + (max(ys) - gy)*s_)
        od.append(to_path(cons, fo)); GEO['opd'].append([[fo(px, py) + (on,) for px, py, on in k] for k in cons])
    sv.append(f'<path id="opd" fill="{WHITE}" stroke="{WHITE}" stroke-width="2.2" stroke-linejoin="miter" d="{" ".join(od)}"/>')
    # water drop: same double-line inline treatment as the numbers (outer line / gap / inner line, hollow centre)
    sD = 1.1; dd = "M0 -22 C10 -8 15 0 15 8 A15 15 0 1 1 -15 8 C-15 0 -10 -8 0 -22 Z"
    tl, gl, cl = t/sD, gp/sD, 2.7/sD
    GEO['drop'] = (x4, BAR_E+34, sD, t, gp, 2.7)
    sv.append(f'''<g id="rain" transform="translate({x4} {BAR_E+34}) scale({sD})"><defs><clipPath id="dropc"><path d="{dd}"/></clipPath>
<mask id="dropm" maskUnits="userSpaceOnUse" x="-30" y="-30" width="60" height="60"><g clip-path="url(#dropc)" fill="none" stroke-linejoin="miter" stroke-miterlimit="4">
<path d="{dd}" stroke="#fff" stroke-width="{2*(tl+gl+cl):.2f}"/><path d="{dd}" stroke="#000" stroke-width="{2*(tl+gl):.2f}"/><path d="{dd}" stroke="#fff" stroke-width="{2*tl:.2f}"/></g></mask></defs>
<rect x="-30" y="-30" width="60" height="60" fill="{WHITE}" mask="url(#dropm)"/></g>''')
    # snowflake: 6 squared (butt-ended) arms with branches
    R = 26; arms = []; GEO['snow'] = (x4, BAR_E+89, [], 3.6)
    for k in range(6):
        a_ = math.radians(k*60 - 90); ux, uy = math.cos(a_), math.sin(a_)
        arms.append(f"M0 0 L{R*ux:.2f} {R*uy:.2f}"); GEO['snow'][2].append((0, 0, R*ux, R*uy))
        px, py = R*.6*ux, R*.6*uy
        for sgn in (-1, 1):
            aa = a_ + sgn*math.radians(60); GEO['snow'][2].append((px, py, px+R*.3*math.cos(aa), py+R*.3*math.sin(aa))); arms.append(f"M{px:.2f} {py:.2f} L{px+R*.3*math.cos(aa):.2f} {py+R*.3*math.sin(aa):.2f}")
    sv.append(f'<path id="snow" transform="translate({x4} {BAR_E+89})" fill="none" stroke="{WHITE}" stroke-width="3.6" stroke-linecap="butt" stroke-linejoin="miter" d="{" ".join(arms)}"/>')
    # ---- full ThriEVe logo, taken as vector paths straight from the box-template PDF
    import json
    P = json.load(open(os.path.join(OUT, "thrieve-pdf-logo-paths.json")))[1:]     # [0] = grey page
    def bbox(d):
        n = [float(v) for v in re.findall(r"-?\d+\.?\d*", d)]; xs, ys = n[0::2], n[1::2]; return min(xs), min(ys), max(xs), max(ys)
    # --- tagline: CONVERSIONS -> INNOVATIONS (re-using the template's own letters; the T is drawn to match)
    def shift(d, dx, dy=0):
        k = [0]
        def f(m):
            k[0] += 1; v = float(m.group(0)); return "%.2f" % (v + dx if k[0] % 2 == 1 else v + dy)
        return re.sub(r"-?\d+\.?\d*", f, d)
    G = {n: P[i-1]["d"] for n, i in dict(C=4, O=5, N=6, V=7, E=8, R=9, S=10, I=11, O2=12, N2=13, S2=14, A=17).items()}
    gb = {n: bbox(d) for n, d in G.items()}
    Ih = gb["I"][3] - gb["I"][1]; Iw = gb["I"][2] - gb["I"][0]; top, bot = gb["I"][1], gb["I"][3]
    tw = gb["N"][2] - gb["N"][0]; tx0 = 0
    Tpath = f"M0.00 {top:.2f} L{tw:.2f} {top:.2f} L{tw:.2f} {top+Iw:.2f} L{tw/2+Iw/2:.2f} {top+Iw:.2f} L{tw/2+Iw/2:.2f} {bot:.2f} L{tw/2-Iw/2:.2f} {bot:.2f} L{tw/2-Iw/2:.2f} {top+Iw:.2f} L0.00 {top+Iw:.2f} Z"
    G["T"] = Tpath; gb["T"] = bbox(Tpath)
    seq = ["I", "N", "N2", "O", "V", "A", "T", "I", "O2", "N", "S"]
    old = [bbox(P[i]["d"]) for i in range(3, 14)]
    xa, xb = old[0][0], old[-1][2]
    widths = [gb[n][2] - gb[n][0] for n in seq]
    # optical spacing: straight sides get a full gap, round/diagonal/overhanging sides get less
    side = dict(I="S", N="S", N2="S", O="R", O2="R", S="R", V="D", A="D", T="T")
    F = {("S","S"):1.0, ("S","R"):.82, ("R","S"):.82, ("R","R"):.66, ("S","D"):.5, ("D","S"):.5, ("R","D"):.38, ("D","R"):.38,
         ("D","D"):.12, ("D","T"):.12, ("T","D"):.12, ("T","S"):.4, ("S","T"):.4, ("T","R"):.3, ("R","T"):.3}
    fac = [F[(side[a_], side[b_])] for a_, b_ in zip(seq, seq[1:])]
    g0 = ((xb - xa) - sum(widths)) / sum(fac)
    slope = (gb["A"][3] - gb["C"][3]) / ((gb["A"][0]+gb["A"][2])/2 - (gb["C"][0]+gb["C"][2])/2)   # the template's tagline baseline is slightly tilted
    srccx = {n: (gb[n][0]+gb[n][2])/2 for n in gb}; srccx["T"] = srccx["I"]
    x = xa; newp = []
    for k, (n, w) in enumerate(zip(seq, widths)):
        dy = slope * ((x + w/2) - srccx[n])
        newp.append({"d": shift(G[n], x - gb[n][0], dy), "fill": "#ffffff"}); x += w + (g0*fac[k] if k < len(fac) else 0)
    P = P[:3] + newp + P[14:]
    bb = [bbox(p["d"]) for p in P]
    x0, y0 = min(q[0] for q in bb), min(q[1] for q in bb); x1, y1 = max(q[2] for q in bb), max(q[3] for q in bb)
    LW = 2*150 + BWID + 2*4; sc = LW/(x1-x0); LH = (y1-y0)*sc
    ty = (BXT+BXB)/2 - LH/2; assert LH + 20 <= BOXH, LH
    paths = []; GEO['logo'] = [cx-LW/2, ty, sc, x0, y0, []]
    for i, p in enumerate(P):
        fill = ORANGE_PDF if (1 <= i <= 2 or 3 <= i < 3+len(seq) or i >= 3+len(seq)+0 and i < 3+len(seq)+3) else p["fill"]      # EV CONVERSIONS USA line is orange in the template
        paths.append(f'<path fill="{fill}" d="{p["d"]}"/>'); GEO['logo'][5].append((p['d'], fill))
    sv.append(f'<g id="logo" transform="translate({cx-LW/2:.2f} {ty:.2f}) scale({sc:.5f}) translate({-x0:.2f} {-y0:.2f})">{"".join(paths)}</g>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">\n' + "\n".join(sv) + '\n</svg>\n'

if __name__ == "__main__":
  for bg, name in ((True, "thrieve-gate-h-pattern-v2-on-grey.svg"), (False, "thrieve-gate-h-pattern-v2-white.svg")):
    open(os.path.join(OUT, name), "w", encoding="utf-8").write(build(bg))
  print("ok")
