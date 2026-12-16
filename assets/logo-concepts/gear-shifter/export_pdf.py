"""Print-ready vector PDF of the ThriEVe gear-shifter design (pure stdlib).
The inline lines of the numbers / drop are true cut-outs (computed inset outlines), no masks or strokes.
usage: [GEO_MODULE=make_alt_v1 OUT_PREFIX=thrieve-alt-v1] py export_pdf.py [page_height_in_pt=612]   (defaults: make_base_v2 / thrieve-base-v2; 612 pt = 8.5 in, the box template height)"""
import os, sys, math, re, zlib, time
OUT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, OUT)
M = __import__(os.environ.get('GEO_MODULE', 'make_base_v2'))
M.build(False); G = M.GEO
W, H = G["W"], G["H"]; K = float(sys.argv[1]) / H if len(sys.argv) > 1 else 612.0 / H
S = 6                                    # raster px per design unit used to compute the inset outlines
T_LINE, T_GAP, C_LINE = M.__dict__.get("T_LINE", 2.7), 2.5, 2.7

def flat_contour(pts, n=14):
    Q = []
    for i, p in enumerate(pts):
        q = pts[(i+1) % len(pts)]; Q.append(p)
        if not p[2] and not q[2]: Q.append(((p[0]+q[0])/2, (p[1]+q[1])/2, True))
    k = next(i for i, p in enumerate(Q) if p[2]); Q = Q[k:] + Q[:k]
    out = [Q[0][:2]]; i = 1; N = len(Q)
    while i <= N:
        p = Q[i % N]
        if p[2]: out.append(p[:2]); i += 1
        else:
            e = Q[(i+1) % N]; s = out[-1]
            for j in range(1, n+1):
                u = j/n; out.append(((1-u)**2*s[0]+2*u*(1-u)*p[0]+u*u*e[0], (1-u)**2*s[1]+2*u*(1-u)*p[1]+u*u*e[1]))
            i += 2
    return out[:-1]

def raster(polys, pad):
    xs = [x for p in polys for x, y in p]; ys = [y for p in polys for x, y in p]
    x0, y0 = min(xs)-pad, min(ys)-pad; nx = int((max(xs)+pad-x0)*S)+2; ny = int((max(ys)+pad-y0)*S)+2
    edges = []
    for p in polys:
        for i in range(len(p)):
            a, b = p[i], p[(i+1) % len(p)]
            if a[1] == b[1]: continue
            if a[1] > b[1]: a, b = b, a
            edges.append((a[1], b[1], a[0], (b[0]-a[0])/(b[1]-a[1])))
    grid = [bytearray(nx) for _ in range(ny)]
    for j in range(ny):
        y = y0 + (j+.5)/S
        xi = sorted(xa+(y-ya)*sl for ya, yb, xa, sl in edges if ya <= y < yb)
        for k in range(0, len(xi)-1, 2):
            i0 = max(0, math.ceil((xi[k]-x0)*S-.5)); i1 = min(nx-1, math.floor((xi[k+1]-x0)*S-.5))
            if i1 >= i0: grid[j][i0:i1+1] = b"\x01"*(i1-i0+1)
    return grid, x0, y0, nx, ny

INF = 1e12
def dt1(f, n, d, v, z):
    k = 0; v[0] = 0; z[0] = -INF; z[1] = INF
    for q in range(1, n):
        while True:
            p = v[k]; s = ((f[q]+q*q)-(f[p]+p*p))/(2*q-2*p)
            if s <= z[k]: k -= 1
            else: break
        k += 1; v[k] = q; z[k] = s; z[k+1] = INF
    k = 0
    for q in range(n):
        while z[k+1] < q: k += 1
        d[q] = (q-v[k])**2 + f[v[k]]

def edt(src, nx, ny):
    """distance (px) from every pixel to the nearest pixel where src is truthy"""
    m = max(nx, ny); v = [0]*m; z = [0.0]*(m+1); d = [0.0]*m; f = [0.0]*m
    D = [[0.0]*nx for _ in range(ny)]
    for i in range(nx):
        for j in range(ny): f[j] = 0.0 if src[j][i] else INF
        dt1(f, ny, d, v, z)
        for j in range(ny): D[j][i] = d[j]
    for j in range(ny):
        row = D[j]
        for i in range(nx): f[i] = row[i]
        dt1(f, nx, d, v, z)
        for i in range(nx): row[i] = math.sqrt(d[i])
    return D

def contours(F, nx, ny, T, x0, y0):
    pos = {}; adj = {}
    def node(kind, i, j):
        key = (kind, i, j)
        if key not in pos:
            if kind == 0: a, b = F[j][i], F[j][i+1]; t = (T-a)/(b-a); pos[key] = (i+t, j)
            else: a, b = F[j][i], F[j+1][i]; t = (T-a)/(b-a); pos[key] = (i, j+t)
            adj[key] = []
        return key
    def link(a, b): adj[a].append(b); adj[b].append(a)
    for j in range(ny-1):
        Fj, Fj1 = F[j], F[j+1]
        for i in range(nx-1):
            a, b, c, d = Fj[i], Fj[i+1], Fj1[i+1], Fj1[i]
            idx = (a > T)*8 + (b > T)*4 + (c > T)*2 + (d > T)
            if idx in (0, 15): continue
            segs = {1: "LB", 2: "BR", 3: "LR", 4: "TR", 6: "TB", 7: "LT", 8: "LT", 9: "TB", 11: "TR", 12: "LR", 13: "BR", 14: "LB"}.get(idx)
            if segs is None:
                cen = (a+b+c+d)/4 > T
                segs = ("LT BR" if cen else "TR LB") if idx == 5 else ("TR LB" if cen else "LT BR")
            for sg in segs.split():
                ks = []
                for ch in sg: ks.append(node(0, i, j) if ch == "T" else node(0, i, j+1) if ch == "B" else node(1, i, j) if ch == "L" else node(1, i+1, j))
                link(ks[0], ks[1])
    seen = set(); loops = []
    for s in list(adj):
        if s in seen: continue
        loop = [s]; seen.add(s); prev = None; cur = s
        while True:
            nxt = [n for n in adj[cur] if n != prev]
            n = nxt[0] if nxt else None
            if n is None or n == s or n in seen: break
            loop.append(n); seen.add(n); prev, cur = cur, n
        if len(loop) > 3: loops.append([(x0+(pos[k][0]+.5)/S, y0+(pos[k][1]+.5)/S) for k in loop])
    return loops

def dp(pts, tol):
    n = len(pts)
    if n < 8: return pts
    far = max(range(n), key=lambda i: (pts[i][0]-pts[0][0])**2 + (pts[i][1]-pts[0][1])**2)
    def run(a, b):
        keep = {a, b}; st = [(a, b)]
        while st:
            i, j = st.pop(); (x1, y1), (x2, y2) = pts[i % n], pts[j % n]; dx, dy = x2-x1, y2-y1; L = math.hypot(dx, dy) or 1e-9
            md, mk = 0, None
            for k in range(i+1, j):
                px, py = pts[k % n]; dd = abs(dy*(px-x1) - dx*(py-y1))/L
                if dd > md: md, mk = dd, k
            if mk is not None and md > tol: keep.add(mk); st += [(i, mk), (mk, j)]
        return sorted(keep)
    ks = sorted(set(run(0, far) + run(far, n)))
    return [pts[k % n] for k in ks if k < n]

def inset(poly_list, r, pad=3.0):
    """loops of the shape eroded by r (design units)"""
    grid, x0, y0, nx, ny = raster(poly_list, pad)
    D = edt([[not c for c in row] for row in grid], nx, ny)      # inside pixels -> distance to nearest outside pixel
    return [dp(l, 0.025) for l in contours(D, nx, ny, r*S + .5, x0, y0)]

def grow(poly_list, r, pad=4.0):
    grid, x0, y0, nx, ny = raster(poly_list, pad)
    D = edt(grid, nx, ny)                                         # outside pixels -> distance to nearest inside pixel
    F = [[-v for v in row] for row in D]
    return [dp(l, 0.025) for l in contours(F, nx, ny, -(r*S + .5), x0, y0)]

# ---------------- PDF drawing ----------------
ops = []
def P(x, y): return "%.3f %.3f" % (x*K, (H-y)*K)
def poly_ops(p): return P(*p[0]) + " m " + " ".join(P(*q) + " l" for q in p[1:]) + " h"
COL = {"white": "0 0 0 0 k", "orange": "0 0.832 1 0 k", "teal": "0 0.682 0.867 rg", "grey": "0 0 0 0.68 k"}
def fillcol(hexc): return {"#ffffff": COL["white"], "#ff2b00": COL["orange"], "#00aedd": COL["teal"], "#525252": COL["grey"]}.get(hexc.lower()) or "%.3f %.3f %.3f rg" % tuple(int(hexc[i:i+2], 16)/255 for i in (1, 3, 5))
def paint(col, polys, rule="f*"): ops.append(col + "\n" + "\n".join(poly_ops(p) for p in polys) + "\n" + rule)
def timed(msg, t0): print("  %-28s %.1fs" % (msg, time.time()-t0)); return time.time()

def build_pdf(bg, fn):
    ops.clear(); w = COL["white"]
    if bg: ops.append(COL["grey"] + "\n0 0 %.3f %.3f re\nf" % (W*K, H*K))
    for cmds, rule in G.get("vec", []):                   # generic vector shapes (H-pattern gate)
        o = []
        for c in cmds:
            if c[0] == "M": o.append(P(c[1], c[2]) + " m")
            elif c[0] == "L": o.append(P(c[1], c[2]) + " l")
            elif c[0] == "C": o.append(" ".join(P(c[i], c[i+1]) for i in (1, 3, 5)) + " c")
            else: o.append("h")
        ops.append(w + "\n" + "\n".join(o) + "\n" + rule)
    for x, y, bw, bh in G.get("bars", []):                      # rounded bars (cubic Bezier ends)
        r = G["bar_r"]; kk = .5523*r; pp = lambda a_, b_: P(a_, b_)
        ops.append(w + "\n" + pp(x+r, y) + " m " + pp(x+bw-r, y) + " l " + pp(x+bw-r+kk, y) + " " + pp(x+bw, y+r-kk) + " " + pp(x+bw, y+r) + " c " +
                   pp(x+bw, y+bh-r) + " l " + pp(x+bw, y+bh-r+kk) + " " + pp(x+bw-r+kk, y+bh) + " " + pp(x+bw-r, y+bh) + " c " +
                   pp(x+r, y+bh) + " l " + pp(x+r-kk, y+bh) + " " + pp(x, y+bh-r+kk) + " " + pp(x, y+bh-r) + " c " +
                   pp(x, y+r) + " l " + pp(x, y+r-kk) + " " + pp(x+r-kk, y) + " " + pp(x+r, y) + " c h\nf")
    for cons in CACHE["num"]: paint(w, cons["band"]); paint(w, cons["core"])
    paint(w, CACHE["opd"]); paint(w, CACHE["drop_band1"]); paint(w, CACHE["drop_band2"])
    sx, sy, segs, wd = G["snow"]; h = wd/2; rects = []
    for x1, y1, x2, y2 in segs:
        dx, dy = x2-x1, y2-y1; L = math.hypot(dx, dy); nx_, ny_ = -dy/L*h, dx/L*h
        rects.append([(sx+x1+nx_, sy+y1+ny_), (sx+x2+nx_, sy+y2+ny_), (sx+x2-nx_, sy+y2-ny_), (sx+x1-nx_, sy+y1-ny_)])
    paint(w, rects, "f")
    tx, ty, sc, lx0, ly0, paths = G["logo"]
    for d, fill in paths:
        toks = re.findall(r"[MLCZ]|-?\d+\.?\d*", d); out = []; i = 0
        def pt(a, b): return P(tx + (float(a)-lx0)*sc, ty + (float(b)-ly0)*sc)
        while i < len(toks):
            c = toks[i]
            if c == "M": out.append(pt(toks[i+1], toks[i+2]) + " m"); i += 3
            elif c == "L": out.append(pt(toks[i+1], toks[i+2]) + " l"); i += 3
            elif c == "C": out.append(" ".join(pt(toks[i+1+2*q], toks[i+2+2*q]) for q in range(3)) + " c"); i += 7
            else: out.append("h"); i += 1
        ops.append(fillcol(fill) + "\n" + "\n".join(out) + "\nf")
    stream = zlib.compress("\n".join(ops).encode(), 9); pw, ph = W*K, H*K
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {pw:.3f} {ph:.3f}] /TrimBox [0 0 {pw:.3f} {ph:.3f}] /Contents 4 0 R /Resources << >> >>".encode(),
            b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(stream) + stream + b"\nendstream"]
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"); off = []
    for i, o in enumerate(objs, 1): off.append(len(out)); out += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
    x = len(out); out += f"xref\n0 {len(objs)+1}\n0000000000 65535 f \n".encode() + "".join("%010d 00000 n \n" % o for o in off).encode()
    out += f"trailer\n<< /Size {len(objs)+1} /Root 1 0 R /Info << /Title (ThriEVe gear shifter - hub box) >> >>\nstartxref\n{x}\n%%EOF\n".encode()
    open(os.path.join(OUT, fn), "wb").write(out); print("wrote", fn, "%.2f x %.2f in" % (pw/72, ph/72))

CACHE = {"num": []}; t0 = time.time()
for cons in G["num"]:
    polys = [flat_contour(k) for k in cons]
    CACHE["num"].append({"band": polys + inset(polys, T_LINE), "core": inset(polys, T_LINE + T_GAP)}); t0 = timed("numeral", t0)
CACHE["opd"] = []
for cons in G["opd"]: CACHE["opd"] += grow([flat_contour(k) for k in cons], 1.1)
t0 = timed("OPD", t0)
dx, dy, sD, t, gp, c = G["drop"]
def cubic(p0, p1, p2, p3, n=40): return [tuple((1-u)**3*p0[k]+3*u*(1-u)**2*p1[k]+3*u*u*(1-u)*p2[k]+u**3*p3[k] for k in (0, 1)) for u in (j/n for j in range(n))]
loc = cubic((0, -22), (10, -8), (15, 0), (15, 8)) + [(15*math.cos(math.radians(a)), 8+15*math.sin(math.radians(a))) for a in range(0, 180, 3)] + cubic((-15, 8), (-15, 0), (-10, -8), (0, -22))
drop = [(dx+x*sD, dy+y*sD) for x, y in loc]
CACHE["drop_band1"] = [drop] + inset([drop], t)
CACHE["drop_band2"] = inset([drop], t+gp) + inset([drop], t+gp+c); t0 = timed("drop", t0)
PFX = os.environ.get("OUT_PREFIX", "thrieve-base-v2")
build_pdf(True, PFX + "-print-proof-on-grey.pdf")
build_pdf(False, PFX + "-print-artwork.pdf")
