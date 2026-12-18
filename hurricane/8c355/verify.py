"""Task 019 check: handle torque of the two-thread screw press. Standard library only: python3 verify.py"""
import math

F = 5000.0                 # N
MU = 0.120
ALPHA = math.radians(15.0)
D1, L1 = 14.0e-3, 4.00e-3  # large thread in the fixed block: pitch diameter, lead
D2, L2 = 10.5e-3, 3.00e-3  # small thread in the slide

def sig(x, n=6):
    return float("%.*g" % (n, x))

mu_e = MU/math.cos(ALPHA)
def up(d, L, m=mu_e):      # tan(lambda + phi'): thread driven against its load
    t = L/(math.pi*d); return (t + m)/(1 - m*t)
def down(d, L, m=mu_e):    # tan(phi' - lambda): load helps the motion, thread still self-locking
    t = L/(math.pi*d); return (m - t)/(1 + m*t)

# Reading of the figure (image1.py, hand1 = hand2 = +1): both threads lean the same way, so same hand.
# One turn: spindle advances L1 through the fixed block, slide backs L2 along the spindle, net L1 - L2.
T1 = F*D1/2*up(D1, L1)
T2 = F*D2/2*down(D2, L2)
T = T1 + T2
print("1. Same hand (key): T1 %.6f + T2 %.6f = %.6f N m -> %.3g" % (T1, T2, T, T))

# 2. second route: force balance on an inclined plane, solved numerically for each thread
def plane(d, L, sense):
    """Tangential force at the pitch radius per unit axial load; sense +1 nut face moves against load, -1 with it."""
    lam = math.atan(L/(math.pi*d))
    # unknown normal force N (per unit axial load W = 1) and tangential drive P; friction mu_e*N opposes sliding
    # axial:      N cos(lam) - sense*mu_e*N sin(lam) = 1
    # tangential: P = sense*N sin(lam) + mu_e*N cos(lam)
    N = 1/(math.cos(lam) - sense*mu_e*math.sin(lam))
    return sense*N*math.sin(lam) + mu_e*N*math.cos(lam)
Tb = F*D1/2*plane(D1, L1, +1) + F*D2/2*plane(D2, L2, -1)
print("2. Wedge force balance: %.6f N m" % Tb)
assert abs(Tb - T) < 1e-9

# 3. energy check: work in = work on specimen + friction work, friction force mu_e*N over the sliding length
def fric_work(d, L, sense):
    lam = math.atan(L/(math.pi*d))
    N = F/(math.cos(lam) - sense*mu_e*math.sin(lam))
    return mu_e*N*math.hypot(math.pi*d, L)
Win = 2*math.pi*T
print("3. Per turn: work in %.6f J, on specimen %.6f J, friction %.6f J" %
      (Win, F*(L1 - L2), fric_work(D1, L1, +1) + fric_work(D2, L2, -1)))
assert abs(Win - F*(L1 - L2) - fric_work(D1, L1, +1) - fric_work(D2, L2, -1)) < 1e-9

# 4. golden-solution chain at 6 significant figures
c = sig(math.cos(ALPHA)); m = sig(MU/c)
t1 = sig(L1/sig(math.pi*D1)); t2 = sig(L2/sig(math.pi*D2))
u = sig(sig(t1 + m)/sig(1 - sig(m*t1))); dn = sig(sig(m - t2)/sig(1 + sig(m*t2)))
T1c = sig(F*D1/2*u); T2c = sig(F*D2/2*dn); Tc = sig(T1c + T2c)
print("4. Six-figure chain: mu' %s tan(lam) %s %s up %s down %s T1 %s T2 %s T %s" % (m, t1, t2, u, dn, T1c, T2c, Tc))

print("5. Wrong routes")
wrong = {
 "opposite hands, both threads driven against load": F*D1/2*up(D1, L1) + F*D2/2*up(D2, L2),
 "same hand, raising torque of small thread subtracted": F*D1/2*up(D1, L1) - F*D2/2*up(D2, L2),
 "same hand, lowering torque subtracted": T1 - T2,
 "no friction, F (L1 - L2) / (2 pi)": F*(L1 - L2)/(2*math.pi),
 "mu used without 1/cos(15 deg)": F*D1/2*up(D1, L1, MU) + F*D2/2*down(D2, L2, MU),
 "small thread only (lowering)": T2,
 "large thread only": T1,
 "no friction, opposite hands": F*(L1 + L2)/(2*math.pi),
}
for k, v in wrong.items():
    print("   %-52s %.6f  (%+.1f %%)" % (k, v, 100*(v/T - 1)))
    assert abs(v/T - 1) > 0.02
assert "%.3g" % T == "8.48" and "%.3g" % Tc == "8.48"
print("KEY 8.48")
