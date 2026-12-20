"""Ray-traced bench photograph of a screw-driven syringe pump.

Usage: image1_source.py [OUT.png] [--W 2400 --H 1500 --ss 2] [--starts 2 --pitch 3.0]
Units mm. World axes: x along the lead screw (motor at -x), y away from the camera, z up.
Lead screw: trapezoidal thread, major diameter 12, crest spacing (pitch) 3.00, --starts interleaved threads
(the task figure has 2, so the lead is 6.00). Carriage with the nut rides on two guide bars and pushes the
plunger of a steel barrel held in the end block; a needle leaves the barrel on the right.
"""
import argparse, math, os, sys
import numpy as np
from PIL import Image, ImageFilter

ap = argparse.ArgumentParser()
ap.add_argument("out", nargs="?", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "image1.png"))
ap.add_argument("--W", type=int, default=2400)
ap.add_argument("--H", type=int, default=1500)
ap.add_argument("--ss", type=int, default=2)
ap.add_argument("--seed", type=int, default=23)
ap.add_argument("--hand1", type=int, default=+1)
ap.add_argument("--starts", type=int, default=2)
ap.add_argument("--pitch", type=float, default=3.0)
ap.add_argument("--cam", type=float, nargs=3, default=[90.0, -600.0, 300.0])     # camera position
ap.add_argument("--look", type=float, nargs=3, default=[36.0, -4.0, 36.0])       # point the camera looks at
ap.add_argument("--llook", type=float, nargs=3, default=[30.0, 0.0, 25.0])       # centre of the shadow map
ap.add_argument("--lwidth", type=float, default=560.0)                           # width covered by the shadow map, mm
ap.add_argument("--width", type=float, default=430.0)                            # scene width at that point, mm
args = ap.parse_args()
rng = np.random.default_rng(args.seed)
ZS = 34.0     # spindle axis height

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

def _unused_needle(o, d, c, half_len, half_w):
    """Flat rhombus in the plane z = c[2], long axis along x."""
    t = (c[2] - o[2])/np.where(d[:, 2] == 0, 1e-30, d[:, 2])
    P = o + t[:, None]*d
    ok = (t > 1e-6) & (np.abs(P[:, 0] - c[0])/half_len + np.abs(P[:, 1] - c[1])/half_w <= 1.0)
    n = np.zeros_like(d); n[:, 2] = 1.0
    return np.where(ok, t, np.inf), n


def thread_radius(P, x0, rmaj, depth, lead, hand):
    """Radius of a trapezoidal thread surface at the points P (profile 30 deg included, crest = root width)."""
    phi = np.arctan2(P[:, 2] - ZS, P[:, 1])          # right-hand angle about +x
    u = (((P[:, 0] - x0)/lead - hand*phi/(2*np.pi))*args.starts) % 1.0
    v = np.abs(u - 0.5)*2.0
    h = np.clip((0.634 - v)/0.268, 0.0, 1.0)
    return rmaj - depth*(1.0 - h), h

def hit_thread(o, d, x0, x1, rmaj, depth, lead, hand):
    A = np.array([x0, 0.0, ZS]); B = np.array([x1, 0.0, ZS])
    t, n = hit_cyl(o, d, A, B, rmaj)
    act = np.isfinite(t)
    idx = np.nonzero(act)[0]
    tt = t[idx].copy(); dd = d[idx]
    alive = np.ones(len(idx), bool); done = np.zeros(len(idx), bool)
    for _ in range(140):
        P = o + tt[:, None]*dd
        rho = np.hypot(P[:, 1], P[:, 2] - ZS)
        r, _h = thread_radius(P, x0, rmaj, depth, lead, hand)
        f = rho - r
        out = (rho > rmaj + 0.02) | (P[:, 0] < x0 - 0.01) | (P[:, 0] > x1 + 0.01)
        alive &= ~(out & ~done)
        done |= alive & (f < 0.004)
        step = np.where(alive & ~done, np.maximum(f, 0.002)*0.26, 0.0)
        tt += step
    P = o + tt[:, None]*dd
    e = 0.01
    def F(Q):
        return np.hypot(Q[:, 1], Q[:, 2] - ZS) - thread_radius(Q, x0, rmaj, depth, lead, hand)[0]
    g = np.stack([F(P + np.array([e, 0, 0])) - F(P - np.array([e, 0, 0])),
                  F(P + np.array([0, e, 0])) - F(P - np.array([0, e, 0])),
                  F(P + np.array([0, 0, e])) - F(P - np.array([0, 0, e]))], 1)
    g /= np.linalg.norm(g, axis=1, keepdims=True)
    ok = alive & done
    t2 = np.full(len(t), np.inf); n2 = np.zeros_like(d)
    t2[idx[ok]] = tt[ok]; n2[idx[ok]] = g[ok]
    return t2, n2


# ---------------- scene ----------------
(M_BENCH, M_BASE, M_BLOCK, M_STEEL, M_THREAD, M_BAR, M_HUB, M_SPEC, M_BRASS) = range(9)
prims = []
def add(kind, params, mat, c, r):
    prims.append((kind, params, mat, np.asarray(c, float), float(r)))
def add_cyl(A, B, r, mat):
    A = np.asarray(A, float); B = np.asarray(B, float)
    add("cyl", (A, B, r), mat, 0.5*(A + B), 0.5*np.linalg.norm(B - A) + r)
def add_box(lo, hi, mat):
    lo = np.asarray(lo, float); hi = np.asarray(hi, float)
    add("box", (lo, hi), mat, 0.5*(lo + hi), 0.5*np.linalg.norm(hi - lo))
def add_thread(x0, x1, rmaj, depth, lead, hand):
    add("thread", (x0, x1, rmaj, depth, lead, hand), M_THREAD, [0.5*(x0 + x1), 0, ZS], 0.5*(x1 - x0) + rmaj)

ZB = 66.0                                                           # barrel axis height
add_box([-160, -48, 0], [150, 48, 10], M_BASE)                     # base plate
add_box([-150, -24, 10], [-84, 24, 14], M_BLOCK)                   # motor foot
add_cyl([-146, 0, ZS], [-88, 0, ZS], 20.0, M_HUB)                  # motor
add_cyl([-88, 0, ZS], [-64, 0, ZS], 17.0, M_STEEL)                 # gearbox
add_cyl([-64, 0, ZS], [-40, 0, ZS], 4.0, M_STEEL)                  # output shaft
add_cyl([-58, 0, ZS], [-44, 0, ZS], 9.0, M_BRASS)                  # coupling
add_box([-40, -38, 10], [-18, 38, 56], M_BLOCK)                    # bearing block
add_box([44, -38, 14], [72, 38, 84], M_BLOCK)                      # carriage with the nut
add_box([122, -38, 10], [144, 38, 88], M_BLOCK)                    # end block, holds barrel and end bearing
for yb in (-25.0, 25.0):
    add_cyl([-18, yb, 22], [122, yb, 22], 5.0, M_BAR)              # guide bars
THREADS = [(-18.0, 122.0, 6.0, 1.75, args.pitch*args.starts, args.hand1)]
for th in THREADS:
    add_thread(*th)
add_cyl([72, 0, ZB], [75, 0, ZB], 9.0, M_STEEL)                    # pusher flange
add_cyl([75, 0, ZB], [104, 0, ZB], 4.0, M_BAR)                     # plunger rod
add_cyl([100, 0, ZB], [176, 0, ZB], 13.0, M_STEEL)                 # barrel
add_cyl([176, 0, ZB], [182, 0, ZB], 5.0, M_BRASS)                  # needle hub
add_cyl([182, 0, ZB], [232, 0, ZB], 0.9, M_BAR)                    # needle

BASE = {M_BASE: (0.42, 0.44, 0.46), M_BLOCK: (0.16, 0.20, 0.27), M_STEEL: (0.42, 0.43, 0.44),
        M_THREAD: (0.44, 0.45, 0.46), M_BAR: (0.46, 0.47, 0.48), M_HUB: (0.07, 0.07, 0.075),
        M_SPEC: (0.72, 0.60, 0.42), M_BRASS: (0.70, 0.55, 0.22)}
SPEC = {M_BENCH: (0.04, 20), M_BASE: (0.30, 35), M_BLOCK: (0.35, 45), M_STEEL: (0.7, 80), M_THREAD: (0.55, 60),
        M_BAR: (0.75, 110), M_HUB: (0.3, 50), M_SPEC: (0.12, 25), M_BRASS: (0.8, 70)}
METALS = [M_STEEL, M_THREAD, M_BAR, M_BRASS, M_BASE]
GLOSSY = [M_STEEL, M_THREAD, M_BAR, M_BRASS, M_BASE, M_BLOCK, M_HUB]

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
        elif kind == "thread":
            t, n = hit_thread(cam.o, d, *prm) if want_normals else hit_cyl(cam.o, d, np.array([prm[0], 0, ZS]), np.array([prm[1], 0, ZS]), prm[2] - 0.5*prm[3])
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
    cam = Cam(args.cam, args.look, args.width, W, H)
    T, ID, Nrm = trace(cam)
    d = cam.rays(0, W, 0, H).reshape(H, W, 3)
    P = cam.o + T[..., None]*d
    N = Nrm.astype(np.float64)

    Lpos = np.array([-240.0, -360.0, 620.0])
    lcam = Cam(Lpos, args.llook, args.lwidth, 4000, 4000)
    TL, _, _ = trace(lcam, want_normals=False, plane=False)
    Pf = P.reshape(-1, 3)
    lx, ly, lz = lcam.project(Pf)
    dl = np.linalg.norm(Pf - Lpos, axis=1)
    lit = np.zeros(H*W)
    offs = [(0, 0), (1.3, 0.4), (-1.1, 0.9), (0.5, -1.4), (-0.7, -1.0), (1.8, 1.6), (-1.9, -0.3), (0.2, 2.0), (-0.4, -2.1)]
    for ox, oy in offs:
        ix = np.clip((lx + ox*1.7).astype(int), 0, lcam.W - 1); iy = np.clip((ly + oy*1.7).astype(int), 0, lcam.H - 1)
        lit += (dl < TL[iy, ix] + 0.9)
    lit = (lit/len(offs)).reshape(H, W)

    L = Lpos - P; L /= np.linalg.norm(L, axis=2, keepdims=True)
    V = -d
    Hh = L + V; Hh /= np.linalg.norm(Hh, axis=2, keepdims=True)
    ndl = np.clip((N*L).sum(2), 0, 1)
    ndh = np.clip((N*Hh).sum(2), 0, 1)
    R = 2*(N*V).sum(2, keepdims=True)*N - V
    sky = np.clip(R[..., 2], 0, 1)**3*0.6 + np.clip((R*np.array([-0.5, -0.6, 0.62])).sum(2), 0, 1)**24

    col = np.zeros((H, W, 3)); spec_k = np.zeros((H, W)); spec_n = np.ones((H, W))
    for m, c in BASE.items(): col[ID == m] = c
    for m, (k, n_) in SPEC.items(): spec_k[ID == m] = k; spec_n[ID == m] = n_
    mb = ID == M_BENCH
    nz = 0.6*vnoise(P, 55.0, 3) + 0.3*vnoise(P, 13.0, 4) + 0.1*vnoise(P, 2.2, 5)
    bench = np.array([0.55, 0.50, 0.42])[None, None, :]*(0.84 + 0.30*nz[..., None])
    col[mb] = bench[mb]
    # faint machining marks on blocks and base, groove shading in the threads
    mk = np.isin(ID, [M_BLOCK, M_BASE])
    col[mk] *= (0.94 + 0.12*vnoise(np.stack([P[..., 0]*0.2 + P[..., 2], P[..., 1]*7.0 + P[..., 2]*7.0], -1), 3.0, 8))[mk][:, None]
    occ = np.ones((H, W))
    mt = ID == M_THREAD
    for (x0, x1, rmaj, depth, lead, hand) in THREADS:
        sel = mt & (P[..., 0] >= x0 - 0.1) & (P[..., 0] <= x1 + 0.1)
        if sel.any():
            _r, h = thread_radius(P[sel], x0, rmaj, depth, lead, hand)
            occ[sel] = 0.42 + 0.58*h
    amb = (0.30 + 0.16*N[..., 2])*occ
    fill = 0.14*np.clip((N*np.array([0.55, -0.75, 0.35])).sum(2), 0, 1)*occ
    diff = col*(amb + fill + 0.92*ndl*lit)[..., None]
    spec = spec_k*(ndh**spec_n)*lit*1.1
    metal = np.isin(ID, METALS)
    img = diff + spec[..., None]*np.where(metal[..., None], 0.5 + 0.5*col, 1.0)
    gl = np.isin(ID, GLOSSY)
    img += (sky*np.where(gl, 0.22, 0.0)*spec_k*occ)[..., None]*np.where(metal[..., None], col, 1.0)
    img = np.clip(img, 0, None)
    img = img.reshape(args.H, ss, args.W, ss, 3).mean((1, 3))
    img = img/(1 + 0.22*img)*1.22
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
