"""Task 019 check: period of the magnet in the sectioned field coil. Standard library only: python3 verify.py"""
import itertools, math

MU0 = 1.25664e-6      # T m / A (given)
A_W = 26.0e-3         # sheet radius, m
I = 0.400             # A
BH = 18.0e-6          # T, horizontal Earth field
T0 = 1.70             # s, period with current off
# section: (turns, near edge, far edge) measured from the magnet, m
SEC = {"10-turn": (10, 27.0e-3, 87.0e-3), "3-turn": (3, -9.0e-3, 9.0e-3), "5-turn": (5, 33.0e-3, 63.0e-3)}

def sig(x, n=6):
    return float("%.*g" % (n, x))

def sheet(N, x1, x2):
    """On-axis field at the origin of a current sheet from x1 to x2 (closed form)."""
    return MU0*N*I/(2*(x2 - x1))*(x2/math.hypot(x2, A_W) - x1/math.hypot(x1, A_W))

def sheet_numeric(N, x1, x2, m=2000):
    """Same field by Simpson integration of ring fields."""
    h = (x2 - x1)/m
    f = lambda x: MU0*(N/(x2 - x1))*I*A_W**2/(2*(A_W**2 + x*x)**1.5)
    s = f(x1) + f(x2) + sum((4 if k % 2 else 2)*f(x1 + k*h) for k in range(1, m))
    return s*h/3

B = {k: sheet(*v) for k, v in SEC.items()}
print("1. Section fields at the magnet (closed form | Simpson), microtesla")
for k, v in SEC.items():
    print("   %-8s %.6f | %.6f" % (k, B[k]*1e6, sheet_numeric(*v)*1e6))

# Reading of the figure (image1.py: SENSE and NEEDLE_RED_TIP; checked there by Biot-Savart on the drawn wire):
#   Earth field BH points toward the red-post end (compass red tip).
#   10-turn and 3-turn sections: field toward the black-post end (against BH).
#   5-turn section: field toward the red-post end (with BH).
SIGN = {"10-turn": -1, "3-turn": -1, "5-turn": +1}
net = BH + sum(SIGN[k]*B[k] for k in B)
T = T0*math.sqrt(BH/abs(net))
print("2. Net axial field %.6f microtesla (positive = toward red post), period %.6f s -> %.3g" % (net*1e6, T, T))

# golden-solution chain at 6 significant figures
def chain(N, x1, x2):
    c2 = sig(x2/sig(math.hypot(x2, A_W))); c1 = sig(x1/sig(math.hypot(x1, A_W)))
    pre = sig(MU0*N*I/(2*(x2 - x1)))
    return sig(pre*sig(c2 - c1))
Bc = {k: chain(*v) for k, v in SEC.items()}
netc = sig(BH + sum(SIGN[k]*Bc[k] for k in Bc))
ratio = sig(BH/abs(netc)); Tc = sig(T0*sig(math.sqrt(ratio)))
print("3. Six-figure chain:", {k: v*1e6 for k, v in Bc.items()}, "net", netc*1e6, "ratio", ratio, "T", Tc)

print("4. All sign patterns (10-turn, 3-turn, 5-turn; + = with Earth field)")
rows = []
for s in itertools.product([1, -1], repeat=3):
    n = BH + s[0]*B["10-turn"] + s[1]*B["3-turn"] + s[2]*B["5-turn"]
    rows.append((T0*math.sqrt(BH/abs(n)), s, n*1e6))
for Tw, s, n in sorted(rows):
    tag = "  <-- key" if s == (-1, -1, 1) else "  (%.1f %% from key)" % (100*(Tw/T - 1))
    print("   %s net %8.4f uT  T = %.6f s%s" % (s, n, Tw, tag))
others = [r[0] for r in rows if r[1] != (-1, -1, 1)]
assert all(abs(x/T - 1) > 0.02 for x in others)
print("5. Other wrong routes")
print("   Earth field left out: T = %.6f s" % (T0*math.sqrt(BH/abs(net - BH))))
print("   field ratio without the square root: %.6f s" % (T0*BH/abs(net)))
print("   long-solenoid field mu0 N I / l for each section: %.6f s" % (T0*math.sqrt(BH/abs(
      BH - MU0*10*I/60e-3 - MU0*3*I/18e-3 + MU0*5*I/30e-3))))
print("   only the 3-turn section: %.6f s" % (T0*math.sqrt(BH/abs(BH - B["3-turn"]))))
assert "%.3g" % T == "1.96" and "%.3g" % Tc == "1.96"
print("KEY 1.96")
