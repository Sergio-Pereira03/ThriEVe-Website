"""Convert the flat-vector page content of the box-template PDF into SVG paths (stdlib only).
usage: py pdf_to_svg.py in.pdf out.json   -> list of {d, fill, tf} in PDF coords (y up)"""
import re, zlib, sys, json
d = open(sys.argv[1], "rb").read()
for m in re.finditer(rb"stream\r?\n", d):
    s = m.end(); e = d.find(b"endstream", s)
    try: t = zlib.decompress(d[s:e])
    except Exception: continue
    if b" cm" in t and b" re" in t: break
toks = t.decode("latin1").split()
H = 612
st = []; M = [1,0,0,1,0,0]; fill = "#000"; cur = []; out = []; stack = []; nums = []
def mul(a, b): return [a[0]*b[0]+a[1]*b[2], a[0]*b[1]+a[1]*b[3], a[2]*b[0]+a[3]*b[2], a[2]*b[1]+a[3]*b[3], a[4]*b[0]+a[5]*b[2]+b[4], a[4]*b[1]+a[5]*b[3]+b[5]]
def P(x, y): return (M[0]*x+M[2]*y+M[4], H-(M[1]*x+M[3]*y+M[5]))
def cmyk(c, m, y, k): return "#%02x%02x%02x" % tuple(round(255*(1-v)*(1-k)) for v in (c, m, y))
for tk in toks:
    try: nums.append(float(tk)); continue
    except ValueError: pass
    n = nums
    if tk == "q": stack.append((M[:], fill))
    elif tk == "Q": M, fill = stack.pop()
    elif tk == "cm": M = mul(n[-6:], M)
    elif tk == "m": cur.append("M%.2f %.2f" % P(*n[-2:]))
    elif tk == "l": cur.append("L%.2f %.2f" % P(*n[-2:]))
    elif tk == "c": a = [P(n[-6], n[-5]), P(n[-4], n[-3]), P(n[-2], n[-1])]; cur.append("C" + " ".join("%.2f %.2f" % p for p in a))
    elif tk == "re":
        x, y, w, h = n[-4:]; p = [P(x, y), P(x+w, y), P(x+w, y+h), P(x, y+h)]; cur.append("M" + " L".join("%.2f %.2f" % q for q in p) + "Z")
    elif tk == "h": cur.append("Z")
    elif tk == "k": fill = cmyk(*n[-4:])
    elif tk == "rg": fill = "#%02x%02x%02x" % tuple(round(255*v) for v in n[-3:])
    elif tk in ("f", "f*", "F"): out.append({"d": " ".join(cur), "fill": fill}); cur = []
    elif tk == "n": cur = []
    nums = []
json.dump(out, open(sys.argv[2], "w"))
print(len(out), "paths;", sorted({o["fill"] for o in out}))
