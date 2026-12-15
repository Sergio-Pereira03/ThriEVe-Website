"""Minimal TrueType outline reader (stdlib): glyph_outline(path, char) -> (contours of (x,y,on), advance, unitsPerEm)."""
import struct
def _tables(d):
    n = struct.unpack(">H", d[4:6])[0]; t = {}
    for i in range(n):
        tag, _, off, ln = struct.unpack(">4sLLL", d[12+16*i:28+16*i]); t[tag.decode()] = (off, ln)
    return t
def glyph_outline(path, ch):
    d = open(path, "rb").read(); T = _tables(d)
    head = T["head"][0]; upm = struct.unpack(">H", d[head+18:head+20])[0]; locfmt = struct.unpack(">h", d[head+50:head+52])[0]
    # cmap format 4
    c = T["cmap"][0]; nt = struct.unpack(">H", d[c+2:c+4])[0]; sub = None
    for i in range(nt):
        pid, eid, off = struct.unpack(">HHL", d[c+4+8*i:c+12+8*i])
        if struct.unpack(">H", d[c+off:c+off+2])[0] == 4 and (pid, eid) in ((3, 1), (0, 3), (0, 4), (3, 0)): sub = c+off
    sc = struct.unpack(">H", d[sub+6:sub+8])[0]//2; ends = struct.unpack(">%dH" % sc, d[sub+14:sub+14+2*sc])
    st = sub+16+2*sc; starts = struct.unpack(">%dH" % sc, d[st:st+2*sc]); dl = struct.unpack(">%dh" % sc, d[st+2*sc:st+4*sc])
    ro = st+4*sc; rof = struct.unpack(">%dH" % sc, d[ro:ro+2*sc]); code = ord(ch); gid = 0
    for i in range(sc):
        if starts[i] <= code <= ends[i]:
            if rof[i] == 0: gid = (code + dl[i]) & 0xFFFF
            else:
                p = ro + 2*i + rof[i] + 2*(code - starts[i]); g = struct.unpack(">H", d[p:p+2])[0]; gid = (g + dl[i]) & 0xFFFF if g else 0
            break
    ng = struct.unpack(">H", d[T["maxp"][0]+4:T["maxp"][0]+6])[0]; lo = T["loca"][0]
    off = struct.unpack(">%dH" % (ng+1), d[lo:lo+2*(ng+1)]) if locfmt == 0 else struct.unpack(">%dL" % (ng+1), d[lo:lo+4*(ng+1)])
    mul = 2 if locfmt == 0 else 1; g0 = T["glyf"][0] + off[gid]*mul; g1 = T["glyf"][0] + off[gid+1]*mul
    nc = struct.unpack(">h", d[g0:g0+2])[0]; assert nc >= 0, "composite glyph not supported"
    p = g0 + 10; ends_ = struct.unpack(">%dH" % nc, d[p:p+2*nc]); p += 2*nc; il = struct.unpack(">H", d[p:p+2])[0]; p += 2 + il
    npts = ends_[-1] + 1; flags = []
    while len(flags) < npts:
        f = d[p]; p += 1; flags.append(f)
        if f & 8:
            r = d[p]; p += 1; flags += [f]*r
    xs, ys = [], []; v = 0
    for f in flags:
        if f & 2: dx = d[p]; p += 1; v += dx if f & 16 else -dx
        elif not f & 16: v += struct.unpack(">h", d[p:p+2])[0]; p += 2
        xs.append(v)
    v = 0
    for f in flags:
        if f & 4: dy = d[p]; p += 1; v += dy if f & 32 else -dy
        elif not f & 32: v += struct.unpack(">h", d[p:p+2])[0]; p += 2
        ys.append(v)
    cons = []; s = 0
    for e in ends_: cons.append([(xs[i], ys[i], bool(flags[i] & 1)) for i in range(s, e+1)]); s = e+1
    return cons, upm
def to_path(cons, fx):
    """fx(x,y)->(X,Y). returns SVG path d (quadratic curves)."""
    out = []
    for pts in cons:
        P = [fx(x, y) + (on,) for x, y, on in pts]
        # insert implied on-curve points between consecutive off-curve points
        Q = []
        for i, p in enumerate(P):
            q = P[(i+1) % len(P)]; Q.append(p)
            if not p[2] and not q[2]: Q.append(((p[0]+q[0])/2, (p[1]+q[1])/2, True))
        k = next(i for i, p in enumerate(Q) if p[2]); Q = Q[k:] + Q[:k]
        out.append("M%.2f %.2f" % Q[0][:2]); i = 1; N = len(Q)
        while i <= N:
            p = Q[i % N]
            if p[2]: out.append("L%.2f %.2f" % p[:2]); i += 1
            else: e = Q[(i+1) % N]; out.append("Q%.2f %.2f %.2f %.2f" % (p[0], p[1], e[0], e[1])); i += 2
        out.append("Z")
    return " ".join(out)
