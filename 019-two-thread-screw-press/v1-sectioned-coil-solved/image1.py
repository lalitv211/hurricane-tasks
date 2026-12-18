"""Ray-traced bench photograph: sectioned field coil on a PVC tube, two terminal posts, pocket compass.

Usage: image1.py [OUT.png] [--W 1600 --H 1200 --ss 2] [--path-only]
Units mm. World axes: x along the tube (red post at +x), y away from the camera, z up.
One length of enamelled copper wire runs red post -> 10-turn section -> 3-turn section -> 5-turn section -> black post.
Winding sense of each section is set by SENSE below (+1: followed from the red end, the wire climbs the
camera-side face and goes over the top to the far side; -1: it comes over the top toward the camera and goes down).
--path-only prints the Biot-Savart field of the drawn wire at the needle position and exits (used by verify.py).
"""
import argparse, math, os, sys
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("out", nargs="?", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "image1.png"))
ap.add_argument("--W", type=int, default=1600)
ap.add_argument("--H", type=int, default=1200)
ap.add_argument("--ss", type=int, default=2)
ap.add_argument("--seed", type=int, default=11)
ap.add_argument("--path-only", action="store_true")
args = ap.parse_args()

# ---------------- geometry ----------------
ZC = 46.0            # tube axis height
RT = 25.2            # tube outer radius
RW = 0.8             # wire radius
AW = RT + RW         # winding radius (26.0)
PITCH = 6.0
RB = 3.0             # bend radius where a link turns into a winding
PHI_G = math.radians(52.0)   # generator line the links run along (0 = camera-side, 90 deg = top)
# sections in the order the current meets them: (x_start, x_end, turns, sense)
SECTIONS = [(87.0, 27.0, 10, +1), (9.0, -9.0, 3, +1), (-33.0, -63.0, 5, -1)]
TUBE_X = (-92.0, 116.0)
NEEDLE_RED_TIP = +1  # compass needle: red (north-seeking) tip points toward +x (the red-post end)
POST_RED = np.array([128.0, -58.0, 0.0])
POST_BLK = np.array([-104.0, -58.0, 0.0])

def surf(u, v):
    phi = v/AW
    return np.array([u, -AW*math.cos(phi), ZC + AW*math.sin(phi)])

def section_uv(x0, x1, n, s, v0):
    """Unrolled centre line (u = x, v = AW*phi) of one section, entered and left along the generator."""
    L0 = math.hypot(PITCH, 2*math.pi*AW)
    ct, st = PITCH/L0, 2*math.pi*AW/L0
    th = math.acos(ct)
    Ls = (2*math.pi*AW*n - 2*RB*(1 - ct))/st            # straight (helical) length
    ext = 2*RB*st + Ls*ct                               # axial extent of bends + helix
    um = 0.5*(x0 + x1)
    S = np.array([um + ext/2, v0])                      # entry point (current runs toward -x)
    e = np.array([-1.0, 0.0]); nrm = np.array([0.0, float(s)])
    pts = []
    for al in np.linspace(0, th, 9):
        pts.append(S + RB*(nrm*(1 - math.cos(al)) + e*math.sin(al)))
    dh = e*ct + nrm*st
    nseg = int(Ls/1.6)
    P0 = pts[-1]
    for k in range(1, nseg//2 + 1):
        pts.append(P0 + dh*Ls*k/nseg)
    # second half by point reflection about the section midpoint
    mid = np.array([um, v0 + s*math.pi*AW*n])
    first = pts if nseg % 2 == 0 else pts
    second = [2*mid - q for q in reversed(first)]
    if np.allclose(second[0], first[-1]):
        second = second[1:]
    return first + second

def build_path():
    v0 = AW*PHI_G
    P = []
    # lead from the red post up to the generator line
    top = surf(TUBE_X[1] - 14.0, v0)
    a0 = POST_RED + np.array([0.0, 0.0, 19.0])
    ctrl = [a0, a0 + np.array([0.0, 9.0, 0.5]), a0 + np.array([-3.0, 24.0, 14.0]),
            top + np.array([4.0, -14.0, -12.0]), top + np.array([2.5, -3.0, 0.2]), top]
    P += spline(ctrl, 10)
    v = v0
    for (x0, x1, n, s) in SECTIONS:
        uv = section_uv(x0, x1, n, s, v)
        P += [surf(u, w) for (u, w) in uv]
        v = uv[-1][1]
    endp = surf(TUBE_X[0] + 14.0, v)
    P.append(endp)
    b0 = POST_BLK + np.array([0.0, 0.0, 19.0])
    ctrl = [endp, endp + np.array([-2.5, -3.0, 0.2]), endp + np.array([-4.0, -14.0, -12.0]),
            b0 + np.array([3.0, 24.0, 14.0]), b0 + np.array([0.0, 9.0, 0.5]), b0]
    P += spline(ctrl, 10)[1:]
    return np.array(P)

def spline(ctrl, n):
    c = [ctrl[0]] + list(ctrl) + [ctrl[-1]]
    out = []
    for i in range(1, len(c) - 2):
        p0, p1, p2, p3 = c[i-1], c[i], c[i+1], c[i+2]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5*((2*p1) + (-p0 + p2)*t + (2*p0 - 5*p1 + 4*p2 - p3)*t*t + (-p0 + 3*p1 - 3*p2 + p3)*t**3))
    out.append(ctrl[-1])
    return out

PATH = build_path()

def biot_savart(P, r0):
    """Field per ampere (tesla) at r0 (mm) of the polyline P (mm), current running along increasing index."""
    A = P[:-1]; B = P[1:]
    dl = (B - A)*1e-3
    rm = (r0 - 0.5*(A + B))*1e-3
    r3 = np.linalg.norm(rm, axis=1)**3
    return 1e-7*(np.cross(dl, rm)/r3[:, None]).sum(0)

if args.path_only:
    b = biot_savart(PATH, np.array([0.0, 0.0, ZC]))
    print("wire points", len(PATH), "length mm %.1f" % np.linalg.norm(np.diff(PATH, axis=0), axis=1).sum())
    print("B per ampere at needle (uT/A): Bx %.4f By %.4f Bz %.4f" % tuple(b*1e6))
    # per section, x component only
    v = AW*PHI_G
    for (x0, x1, n, s) in SECTIONS:
        uv = section_uv(x0, x1, n, s, v); v = uv[-1][1]
        Q = np.array([surf(u, w) for (u, w) in uv])
        print("section %2d turns sense %+d: Bx %.4f uT/A, drawn extent x %.2f .. %.2f" %
              (n, s, biot_savart(Q, np.array([0.0, 0.0, ZC]))[0]*1e6, Q[:, 0].max(), Q[:, 0].min()))
    print("compass red tip points toward %sx" % ("+" if NEEDLE_RED_TIP > 0 else "-"))
    sys.exit(0)

from PIL import Image, ImageFilter
rng = np.random.default_rng(args.seed)

# ---------------- primitives (all rays of one camera share the origin o) ----------------
def hit_capsule(o, d, A, B, r):
    ba = B - A; oa = o - A
    baba = ba @ ba; bard = d @ ba; baoa = oa @ ba; rdoa = d @ oa; oaoa = oa @ oa
    a = baba - bard*bard; b = baba*rdoa - baoa*bard; c = baba*oaoa - baoa*baoa - r*r*baba
    h = b*b - a*c
    t = np.full(d.shape[0], np.inf); n = np.zeros_like(d)
    ok = h >= 0
    sq = np.sqrt(np.where(ok, h, 0.0))
    tb = (-b - sq)/np.where(a == 0, 1e-30, a)
    y = baoa + tb*bard
    body = ok & (y > 0) & (y < baba) & (tb > 1e-6)
    t[body] = tb[body]
    if body.any():
        Pb = o + tb[body, None]*d[body]
        n[body] = Pb - A - (y[body]/baba)[:, None]*ba
    for C, sel in ((A, y <= 0), (B, y >= baba)):
        oc = o - C
        b2 = d @ oc; c2 = oc @ oc - r*r
        h2 = b2*b2 - c2
        ts = -b2 - np.sqrt(np.where(h2 > 0, h2, 0.0))
        cap = (h2 > 0) & (ts > 1e-6) & (ts < t) & (sel | ~ok)
        t[cap] = ts[cap]
        if cap.any():
            n[cap] = o + ts[cap, None]*d[cap] - C
    nn = np.linalg.norm(n, axis=1, keepdims=True)
    return t, n/np.where(nn == 0, 1, nn)

def hit_cyl(o, d, A, B, r):
    ba = B - A; oc = o - A
    baba = ba @ ba; bard = d @ ba; baoc = oc @ ba
    k2 = baba - bard*bard; k1 = baba*(d @ oc) - baoc*bard; k0 = baba*(oc @ oc) - baoc*baoc - r*r*baba
    h = k1*k1 - k2*k0
    t = np.full(d.shape[0], np.inf); n = np.zeros_like(d)
    ok = h >= 0
    sq = np.sqrt(np.where(ok, h, 0.0))
    tb = (-k1 - sq)/np.where(k2 == 0, 1e-30, k2)
    y = baoc + tb*bard
    body = ok & (y > 0) & (y < baba) & (tb > 1e-6)
    t[body] = tb[body]
    if body.any():
        n[body] = (oc + tb[body, None]*d[body] - (y[body]/baba)[:, None]*ba)/r
    tc = (np.where(y < 0, 0.0, baba) - baoc)/np.where(bard == 0, 1e-30, bard)
    cap = ok & ~body & (np.abs(k1 + k2*tc) < sq) & (tc > 1e-6)
    t[cap] = tc[cap]
    if cap.any():
        n[cap] = (ba/math.sqrt(baba))*np.sign(y[cap])[:, None]
    return t, n

def hit_box(o, d, lo, hi):
    inv = 1.0/np.where(d == 0, 1e-30, d)
    t1 = (lo - o)*inv; t2 = (hi - o)*inv
    tn = np.minimum(t1, t2); tf = np.maximum(t1, t2)
    tnear = tn.max(1); tfar = tf.min(1)
    ok = (tnear < tfar) & (tnear > 1e-6)
    t = np.where(ok, tnear, np.inf)
    ax = tn.argmax(1)
    n = np.zeros_like(d)
    n[np.arange(len(d)), ax] = -np.sign(d[np.arange(len(d)), ax])
    return t, n

def hit_needle(o, d, c, half_len, half_w):
    """Flat rhombus in the plane z = c[2], long axis along x."""
    t = (c[2] - o[2])/np.where(d[:, 2] == 0, 1e-30, d[:, 2])
    P = o + t[:, None]*d
    ok = (t > 1e-6) & (np.abs(P[:, 0] - c[0])/half_len + np.abs(P[:, 1] - c[1])/half_w <= 1.0)
    n = np.zeros_like(d); n[:, 2] = 1.0
    return np.where(ok, t, np.inf), n

# ---------------- scene ----------------
M_BENCH, M_TUBE, M_CHEEK, M_WIRE, M_RED, M_BLK, M_BLOCK, M_METAL, M_CRADLE, M_CASE, M_DIAL, M_NEEDLE, M_PIVOT = range(13)
prims = []   # (kind, params, material, bounding centre, bounding radius)
def add(kind, params, mat, c, r):
    prims.append((kind, params, mat, np.asarray(c, float), float(r)))

def add_cyl(A, B, r, mat):
    A = np.asarray(A, float); B = np.asarray(B, float)
    add("cyl", (A, B, r), mat, 0.5*(A + B), 0.5*np.linalg.norm(B - A) + r)

def add_box(lo, hi, mat):
    lo = np.asarray(lo, float); hi = np.asarray(hi, float)
    add("box", (lo, hi), mat, 0.5*(lo + hi), 0.5*np.linalg.norm(hi - lo))

# tube, end cheeks, cradles
add_cyl([TUBE_X[0], 0, ZC], [TUBE_X[1], 0, ZC], RT, M_TUBE)
for xe, sgn in ((TUBE_X[0], -1), (TUBE_X[1], 1)):
    add_cyl([xe, 0, ZC], [xe + sgn*5.0, 0, ZC], RT + 3.5, M_CHEEK)
    xc = xe - sgn*5.0
    add_box([xc - 5.0, -24.0, 0.0], [xc + 5.0, 24.0, ZC - 14.0], M_CRADLE)
# wire
for A, B in zip(PATH[:-1], PATH[1:]):
    add("cap", (A, B, RW), M_WIRE, 0.5*(A + B), 0.5*np.linalg.norm(B - A) + RW)
# terminal posts on small blocks
for Pp, mat in ((POST_RED, M_RED), (POST_BLK, M_BLK)):
    add_box(Pp + np.array([-13.0, -10.0, 0.0]), Pp + np.array([13.0, 10.0, 8.0]), M_BLOCK)
    add_cyl(Pp + np.array([0, 0, 8.0]), Pp + np.array([0, 0, 12.0]), 5.0, M_METAL)
    add_cyl(Pp + np.array([0, 0, 12.0]), Pp + np.array([0, 0, 17.5]), 2.2, M_METAL)
    add_cyl(Pp + np.array([0, 0, 17.5]), Pp + np.array([0, 0, 29.0]), 6.0, mat)
# pocket compass
CC = np.array([18.0, -92.0, 0.0])
add_cyl(CC, CC + np.array([0, 0, 9.0]), 25.0, M_CASE)
add_cyl(CC + np.array([0, 0, 9.0]), CC + np.array([0, 0, 9.3]), 22.5, M_DIAL)
add_cyl(CC + np.array([0, 0, 9.3]), CC + np.array([0, 0, 12.6]), 1.3, M_PIVOT)
NC_ = CC + np.array([0, 0, 12.0])
add("needle", (NC_, 18.5, 2.6), M_NEEDLE, NC_, 19.0)

BASE = {M_TUBE: (0.80, 0.81, 0.80), M_CHEEK: (0.05, 0.05, 0.055), M_WIRE: (0.74, 0.36, 0.13),
        M_RED: (0.72, 0.05, 0.05), M_BLK: (0.045, 0.045, 0.05), M_BLOCK: (0.13, 0.10, 0.08),
        M_METAL: (0.70, 0.68, 0.62), M_CRADLE: (0.62, 0.47, 0.29), M_CASE: (0.66, 0.52, 0.22),
        M_DIAL: (0.93, 0.92, 0.88), M_PIVOT: (0.75, 0.62, 0.30)}
SPEC = {M_BENCH: (0.04, 20), M_TUBE: (0.18, 40), M_CHEEK: (0.25, 60), M_WIRE: (0.85, 55), M_RED: (0.45, 70),
        M_BLK: (0.35, 70), M_BLOCK: (0.10, 30), M_METAL: (0.9, 90), M_CRADLE: (0.05, 15), M_CASE: (0.7, 60),
        M_DIAL: (0.05, 20), M_NEEDLE: (0.3, 50), M_PIVOT: (0.8, 80)}

# ---------------- cameras ----------------
class Cam:
    def __init__(self, pos, look, width_at_target, W, H):
        self.o = np.asarray(pos, float)
        f = np.asarray(look, float) - self.o
        self.dist = np.linalg.norm(f); f /= self.dist
        r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r)
        u = np.cross(r, f)
        self.f, self.r, self.u, self.W, self.H = f, r, u, W, H
        self.k = W*self.dist/width_at_target           # pixels per unit tangent
    def project(self, P):
        q = P - self.o
        z = q @ self.f
        return self.W/2 + self.k*(q @ self.r)/z, self.H/2 - self.k*(q @ self.u)/z, z
    def rays(self, x0, x1, y0, y1):
        xs = (np.arange(x0, x1) + 0.5 - self.W/2)/self.k
        ys = -(np.arange(y0, y1) + 0.5 - self.H/2)/self.k
        X, Y = np.meshgrid(xs, ys)
        d = self.f + X[..., None]*self.r + Y[..., None]*self.u
        d /= np.linalg.norm(d, axis=2, keepdims=True)
        return d.reshape(-1, 3)

def trace(cam, want_normals=True, plane=True):
    W, H = cam.W, cam.H
    T = np.full((H, W), np.inf); ID = np.full((H, W), -1, np.int16)
    Nrm = np.zeros((H, W, 3), np.float32) if want_normals else None
    if plane:
        d = cam.rays(0, W, 0, H)
        t = -cam.o[2]/np.where(d[:, 2] >= 0, -1e-9, d[:, 2])
        t = np.where((d[:, 2] < 0), t, np.inf).reshape(H, W)
        T[:] = t; ID[np.isfinite(t)] = M_BENCH
        if want_normals: Nrm[..., 2] = 1.0
    for (kind, prm, mat, c, r) in prims:
        px, py, z = cam.project(c)
        if z <= 1.0: continue
        rp = cam.k*r/z*1.15 + 2
        x0, x1 = int(max(0, px - rp)), int(min(W, px + rp + 1))
        y0, y1 = int(max(0, py - rp)), int(min(H, py + rp + 1))
        if x0 >= x1 or y0 >= y1: continue
        d = cam.rays(x0, x1, y0, y1)
        if kind == "cap": t, n = hit_capsule(cam.o, d, *prm)
        elif kind == "cyl": t, n = hit_cyl(cam.o, d, *prm)
        elif kind == "box": t, n = hit_box(cam.o, d, *prm)
        else: t, n = hit_needle(cam.o, d, *prm)
        t = t.reshape(y1 - y0, x1 - x0)
        sub = T[y0:y1, x0:x1]
        better = t < sub
        if better.any():
            sub[better] = t[better]
            ID[y0:y1, x0:x1][better] = mat
            if want_normals:
                Nrm[y0:y1, x0:x1][better] = n.reshape(y1 - y0, x1 - x0, 3)[better]
    return T, ID, Nrm

def vnoise(P, scale, seed):
    """Smooth value noise on the bench plane."""
    g = np.random.default_rng(seed).random((64, 64))
    x = P[..., 0]/scale; y = P[..., 1]/scale
    xi = np.floor(x).astype(int); yi = np.floor(y).astype(int)
    fx = x - xi; fy = y - yi
    fx = fx*fx*(3 - 2*fx); fy = fy*fy*(3 - 2*fy)
    a = g[yi % 64, xi % 64]; b = g[yi % 64, (xi + 1) % 64]; c = g[(yi + 1) % 64, xi % 64]; e = g[(yi + 1) % 64, (xi + 1) % 64]
    return (a*(1 - fx) + b*fx)*(1 - fy) + (c*(1 - fx) + e*fx)*fy

def main():
    ss = args.ss
    W, H = args.W*ss, args.H*ss
    cam = Cam([165.0, -560.0, 330.0], [12.0, -22.0, 30.0], 318.0, W, H)
    T, ID, Nrm = trace(cam)
    d = cam.rays(0, W, 0, H).reshape(H, W, 3)
    P = cam.o + T[..., None]*d
    N = Nrm.astype(np.float64)
    hit = np.isfinite(T)

    # key lamp with a shadow map
    Lpos = np.array([-260.0, -330.0, 640.0])
    lcam = Cam(Lpos, [10.0, -25.0, 20.0], 430.0, 3600, 3600)
    TL, _, _ = trace(lcam, want_normals=False, plane=False)
    lx, ly, lz = lcam.project(P.reshape(-1, 3))
    dl = np.linalg.norm(P.reshape(-1, 3) - Lpos, axis=1)
    lit = np.zeros(H*W)
    offs = [(0, 0), (1.3, 0.4), (-1.1, 0.9), (0.5, -1.4), (-0.7, -1.0), (1.8, 1.6), (-1.9, -0.3), (0.2, 2.0), (-0.4, -2.1)]
    for ox, oy in offs:
        ix = np.clip((lx + ox*1.6).astype(int), 0, lcam.W - 1); iy = np.clip((ly + oy*1.6).astype(int), 0, lcam.H - 1)
        lit += (dl < TL[iy, ix] + 0.45)
    lit = (lit/len(offs)).reshape(H, W)

    L = Lpos - P; L /= np.linalg.norm(L, axis=2, keepdims=True)
    V = -d
    Hh = L + V; Hh /= np.linalg.norm(Hh, axis=2, keepdims=True)
    ndl = np.clip((N*L).sum(2), 0, 1)
    ndh = np.clip((N*Hh).sum(2), 0, 1)
    # soft overhead "window" reflection for the glossy parts
    R = 2*(N*V).sum(2, keepdims=True)*N - V
    sky = np.clip(R[..., 2], 0, 1)**3*0.6 + np.clip((R*np.array([-0.5, -0.6, 0.62])).sum(2), 0, 1)**24

    col = np.zeros((H, W, 3))
    spec_k = np.zeros((H, W)); spec_n = np.ones((H, W))
    for m, c in BASE.items():
        col[ID == m] = c
    for m, (k, n_) in SPEC.items():
        spec_k[ID == m] = k; spec_n[ID == m] = n_
    # bench: pale laminate with soft mottling and fine speckle
    mb = ID == M_BENCH
    nz = 0.6*vnoise(P, 55.0, 3) + 0.3*vnoise(P, 13.0, 4) + 0.1*vnoise(P, 2.2, 5)
    bench = np.array([0.50, 0.53, 0.52])[None, None, :]*(0.86 + 0.28*nz[..., None])
    col[mb] = bench[mb]
    # wood grain on the cradles
    mc = ID == M_CRADLE
    gr = 0.85 + 0.3*vnoise(np.stack([P[..., 2]*6.0, P[..., 1] + P[..., 0]*0.3], -1), 9.0, 6)
    col[mc] *= gr[mc][:, None]
    # dial: tick marks every 30 degrees, a thin ring
    md = ID == M_DIAL
    q = P - CC
    rr = np.hypot(q[..., 0], q[..., 1]); ang = np.degrees(np.arctan2(q[..., 1], q[..., 0])) - 17.0
    tick = (np.abs(((ang + 15.0) % 30.0) - 15.0)*np.pi/180.0*rr < 0.45) & (rr > 17.0) & (rr < 21.0)
    ring = np.abs(rr - 21.6) < 0.25
    col[md & (tick | ring)] = (0.12, 0.12, 0.13)
    # needle: red half toward NEEDLE_RED_TIP, blued steel half the other way
    mn = ID == M_NEEDLE
    redhalf = (P[..., 0] - CC[0])*NEEDLE_RED_TIP > 0
    col[mn & redhalf] = (0.78, 0.07, 0.06)
    col[mn & ~redhalf] = (0.82, 0.83, 0.85)

    amb = 0.30 + 0.16*N[..., 2]
    fill = 0.14*np.clip((N*np.array([0.55, -0.75, 0.35])).sum(2), 0, 1)
    diff = col*(amb + fill + 0.92*ndl*lit)[..., None]
    spec = spec_k*(ndh**spec_n)*lit*1.1
    metal = np.isin(ID, [M_WIRE, M_METAL, M_CASE, M_PIVOT])
    img = diff + spec[..., None]*np.where(metal[..., None], 0.5 + 0.5*col, 1.0)
    gl = np.isin(ID, [M_WIRE, M_METAL, M_CASE, M_PIVOT, M_RED, M_BLK, M_CHEEK])
    img += (sky*np.where(gl, 0.22, 0.0)*spec_k)[..., None]*np.where(metal[..., None], col, 1.0)
    img[~hit] = 0.5

    img = np.clip(img, 0, None)
    img = img.reshape(args.H, ss, args.W, ss, 3).mean((1, 3))
    img = img/(1 + 0.22*img)*1.22                       # gentle shoulder
    yy, xx = np.mgrid[0:args.H, 0:args.W]
    rv = np.hypot((xx - args.W/2)/(args.W/2), (yy - args.H/2)/(args.W/2))
    img *= (1 - 0.16*rv**2.2)[..., None]
    img = np.clip(img, 0, 1)**(1/2.2)
    im = Image.fromarray((img*255 + 0.5).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.55))
    arr = np.asarray(im).astype(np.float64)
    arr += rng.normal(0, 1.6, arr.shape) + rng.normal(0, 0.9, arr.shape[:2])[..., None]
    Image.fromarray(np.clip(arr + 0.5, 0, 255).astype(np.uint8), "RGB").save(args.out)
    print("wrote", args.out)

main()
