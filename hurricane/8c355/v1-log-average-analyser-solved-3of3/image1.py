"""Builds image1.png: screen capture of a swept spectrum analyser with two log-averaged noise traces.
Run: /root/.venvs/chem/bin/python image1.py   (numpy, matplotlib). Writes only image1.png in this folder.
Traces are simulated the way the instrument makes them: every sweep point is one sample of envelope power
(exponentially distributed for Gaussian noise), converted to dBm, and 1000 sweeps are averaged in dB."""
import math, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
kB = 1.380649e-23
R, Rb, T0, A, Z, RBW = 10.0e3, 100.0e3, 295.0, 1000.0, 50.0, 1000.0
T_TRUE, EN = 160.8, 3.2e-9                    # plate temperature (K), preamp voltage noise (V/sqrt(Hz))
MK_F, MK1, MK2 = 60.0e3, -59.35, -69.12      # marker frequency (Hz) and the two readouts (dBm)
NAVG, NPTS = 1000, 1001
F0, F1 = 10.0e3, 110.0e3

Bn = RBW * math.sqrt(math.pi / (4 * math.log(2)))
Rp = R * Rb / (R + Rb)
rng = np.random.default_rng(19)
f = np.linspace(F0, F1, NPTS)
en2 = EN ** 2 * (1 + (14.0e3 / f) ** 2.2 * 0.35)          # slight low-frequency rise of preamp noise
S_node = 4 * kB * (T_TRUE / R + T0 / Rb) * Rp ** 2
spur = lambda fc, w: np.exp(-4 * math.log(2) * ((f - fc) / w) ** 2)   # Gaussian RBW shape of a CW pickup line
pick = 2.5e-10 * spur(33.2e3, RBW) + 6.0e-11 * spur(99.6e3, RBW)      # W, same pickup on both traces


def trace(p_noise):
    """Mean over NAVG sweeps of the dB reading; noise power is exponential, CW pickup adds coherently on average."""
    acc = np.zeros(NPTS)
    for _ in range(NAVG):
        acc += 10 * np.log10((p_noise * rng.exponential(1.0, NPTS) + pick) / 1e-3)
    return acc / NAVG


t1 = trace((S_node + en2) * A * A / Z * Bn)
t2 = trace(en2 * A * A / Z * Bn)
i_mk = int(round((MK_F - F0) / (F1 - F0) * (NPTS - 1)))
t1 += MK1 - t1[i_mk - 15:i_mk + 16].mean()                # set the level so the markers sit on the readouts
t2 += MK2 - t2[i_mk - 15:i_mk + 16].mean()
t1[i_mk], t2[i_mk] = MK1, MK2

BG, GRID, TXT, C1, C2 = "#0b0f14", "#3a4654", "#d6dde6", "#f2d21b", "#35c8f0"
plt.rcParams["font.family"] = "DejaVu Sans Mono"
fig = plt.figure(figsize=(16, 10), dpi=100, facecolor=BG)
ax = fig.add_axes([0.075, 0.33, 0.85, 0.555], facecolor="#05080b")
REF = -30.0
ax.set_xlim(F0, F1); ax.set_ylim(REF - 100, REF)
ax.set_xticks(np.linspace(F0, F1, 11)); ax.set_yticks(np.arange(REF - 100, REF + 1, 10))
ax.grid(True, color=GRID, lw=0.8)
ax.tick_params(length=0, labelbottom=False, labelcolor=TXT, labelsize=11)
for s in ax.spines.values():
    s.set_color("#8b98a8"); s.set_linewidth(1.2)
ax.plot(f, t2, color=C2, lw=1.0)
ax.plot(f, t1, color=C1, lw=1.0)
for y, c, n in ((MK1, C1, "1"), (MK2, C2, "2")):
    ax.plot([MK_F], [y], marker="D", ms=7, mfc="none", mec="#ffffff", mew=1.3)
    ax.text(MK_F, y + 2.6, n, color="#ffffff", fontsize=11, ha="center", va="bottom")


def T(x, y, s, c=TXT, size=12, **kw):
    fig.text(x, y, s, color=c, fontsize=size, **kw)


T(0.075, 0.955, "SPECTRUM ANALYZER", size=13, weight="bold")
T(0.925, 0.955, "Swept SA   Input: RF 50 Ω DC   Trig: Free Run", ha="right")
T(0.075, 0.915, "Ref -30.00 dBm"); T(0.255, 0.915, "Att 10 dB"); T(0.40, 0.915, "Preamp Off")
T(0.925, 0.915, "Mkr1 60.000 kHz   -59.35 dBm", c=C1, ha="right")
T(0.075, 0.893, "Log 10 dB/div"); T(0.925, 0.893, "Mkr2 60.000 kHz   -69.12 dBm", c=C2, ha="right")
T(0.075, 0.300, "Start 10.000 kHz"); T(0.50, 0.300, "Span 100.000 kHz", ha="center")
T(0.925, 0.300, "Stop 110.000 kHz", ha="right")
T(0.075, 0.272, "RBW 1.00 kHz"); T(0.50, 0.272, "VBW 3.0 kHz", ha="center")
T(0.925, 0.272, "Sweep 251 ms (1001 pts)", ha="right")

# settings tables under the graticule, as the instrument lists them
box = fig.add_axes([0.075, 0.04, 0.85, 0.20], facecolor="#10161d")
box.set_xlim(0, 1); box.set_ylim(0, 1); box.set_xticks([]); box.set_yticks([])
for s in box.spines.values():
    s.set_color(GRID)
box.plot([0.535, 0.535], [0, 1], color=GRID, lw=1)
cols = (0.015, 0.085, 0.185, 0.285, 0.395)
for x, h in zip(cols, ("Trace", "Mode", "Det", "Avg type", "Count")):
    box.text(x, 0.80, h, color="#8fa0b3", fontsize=11.5)
for y, c, row in ((0.52, C1, ("1", "Average", "Sample", "Log", "1000/1000")),
                  (0.26, C2, ("2", "Average", "Sample", "Log", "1000/1000"))):
    for x, s in zip(cols, row):
        box.text(x, y, s, color=c if x == cols[0] else TXT, fontsize=11.5)
box.text(0.015, 0.04, "RBW filter: Gaussian, -3 dB", color=TXT, fontsize=11.5)
mcols = (0.55, 0.61, 0.69, 0.84)
for x, h in zip(mcols, ("Mkr", "Trace", "X", "Y")):
    box.text(x, 0.80, h, color="#8fa0b3", fontsize=11.5)
for y, c, row in ((0.52, C1, ("1", "1", "60.000 kHz", "-59.35 dBm")),
                  (0.26, C2, ("2", "2", "60.000 kHz", "-69.12 dBm"))):
    for x, s in zip(mcols, row):
        box.text(x, y, s, color=c if x == mcols[0] else TXT, fontsize=11.5)
fig.savefig(os.path.join(HERE, "image1.png"), facecolor=BG)
