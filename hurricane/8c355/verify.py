#!/usr/bin/env python3
"""Task 019 check: steady flow of a screw-driven syringe pump whose lead screw has a two-start thread.
Standard library only. Prints the key, an independent check and the wrong routes."""
import math

p, d2, flank, mu = 3.00e-3, 10.5e-3, math.radians(15.0), 0.120      # thread
D, eta, a, l = 30.0e-3, 1.20, 0.500e-3, 50.0e-3                      # barrel bore, viscosity, needle radius, length
Ts, w0 = 6.00, 30.0                                                  # gearmotor stall torque, no-load speed


def flow(starts=2, flank_corr=True, friction=True, lead=None):
    L = starts * p if lead is None else lead
    tl = L / (math.pi * d2)
    mue = (mu / math.cos(flank) if flank_corr else mu) if friction else 0.0
    k = (tl + mue) / (1 - mue * tl)                  # torque = F * d2/2 * k (driving against the load)
    Ap = math.pi * D ** 2 / 4
    Rh = 8 * eta * l / (math.pi * a ** 4)            # Poiseuille resistance
    c = Ap ** 2 * Rh * (L / (2 * math.pi)) * (d2 / 2) * k   # load torque per unit angular speed
    w = Ts / (Ts / w0 + c)
    Q = Ap * L * w / (2 * math.pi)
    return Q * 1e9, dict(L=L, tl=tl, mue=mue, k=k, Ap=Ap, Rh=Rh, c=c, w=w, v=L * w / (2 * math.pi),
                         pressure=Rh * Q, F=Rh * Q * Ap, T=Ts * (1 - w / w0))


Q, d = flow()
print("KEY  Q = %.6g mm^3/s" % Q)
for k_, v in d.items():
    print("   %-8s %.6g" % (k_, v))

# independent check: power balance. Motor power = pressure work / thread efficiency.
eff = d["tl"] / d["k"]
print("check: motor power %.6g W, hydraulic power / efficiency %.6g W" % (d["T"] * d["w"], d["pressure"] * Q * 1e-9 / eff))
# independent check 2: solve the torque balance by bisection on w
lo, hi = 0.0, w0
for _ in range(200):
    w = 0.5 * (lo + hi)
    v = 2 * p * w / (2 * math.pi); F = d["Ap"] ** 2 * d["Rh"] * v
    phi = math.atan(mu / math.cos(flank)); lam = math.atan(2 * p / (math.pi * d2))
    if Ts * (1 - w / w0) > F * d2 / 2 * math.tan(lam + phi): lo = w
    else: hi = w
print("check: bisection Q = %.6g mm^3/s" % (d["Ap"] * 2 * p * w / (2 * math.pi) * 1e9))

print("\nwrong routes (mm^3/s, %% from key):")
for name, kw in (("single-start, lead = pitch (the trap)", dict(starts=1)),
                 ("four-start", dict(starts=4)), ("three-start", dict(starts=3)),
                 ("two-start, flank correction left out", dict(flank_corr=False)),
                 ("two-start, no thread friction", dict(friction=False)),
                 ("single-start, no flank correction", dict(starts=1, flank_corr=False)),
                 ("single-start, no thread friction", dict(starts=1, friction=False))):
    q = flow(**kw)[0]
    print("   %-42s %.6g  (%+.1f %%)" % (name, q, 100 * (q / Q - 1)))
# needle diameter taken as radius, lowering formula
