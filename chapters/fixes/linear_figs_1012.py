"""Explanatory drawings for the linear week 4-6 exam exercises (his request 10/12/2026: "draw what the data mean").
Writes web/public/fig/linear/<exercise8>_<name>.png. Run: python3 chapters/fixes/linear_figs_1012.py"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import schemdraw  # noqa: E402
import schemdraw.elements as elm  # noqa: E402
from schemdraw import flow  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "web/public/fig/linear"
OUT.mkdir(parents=True, exist_ok=True)
BLUE, RED, GREEN = "#1f5fbf", "#c0392b", "#1e8449"


def save(d, name):
    d.save(str(OUT / f"{name}.png"), dpi=150)
    print("saved", name)


def dot(d, xy, label=None, loc="top", color="black"):
    d += elm.Dot().at(xy).color(color)
    if label:
        dx, dy = {"left": (-0.2, 0), "right": (0.2, 0), "top": (0, 0.2), "bottom": (0, -0.2)}[loc]
        d += elm.Label().at((xy[0] + dx, xy[1] + dy)).label(label, loc=loc, color=color, fontsize=13)


# ---------------------------------------------------------------- e50f5349: two op-amps, positive feedback loop
def amp2(solution):
    with schemdraw.Drawing(show=False) as d:
        d.config(fontsize=13, unit=2.5)
        u1 = elm.Opamp(leads=True).flip()  # (+) on top, (-) below: the A column goes down without crossing Vin
        d += u1
        # Vin -> (+) of U1
        d += elm.Line().at(u1.in2).left(1.6)
        d += elm.Dot(open=True).label("$V_{in}$", "left")
        # node A = (-) of U1, down the left column
        Ax = u1.in1[0] - 0.9
        A = (Ax, u1.in1[1])
        d += elm.Line().at(u1.in1).to(A)
        # lower op-amp U2 drawn pointing left: output (Vy) on the left, inputs on the right, (-) on top
        vy = (u1.in1[0] + 1.2, u1.out[1] - 4.5)
        u2 = elm.Opamp(leads=True).left().flip().anchor("out").at(vy)
        d += u2
        d += elm.Line().at(A).to((Ax, vy[1]))
        d += elm.Resistor().at(vy).to((Ax, vy[1])).label("$R_3$", loc="bottom")
        d += elm.Resistor().at((Ax, vy[1])).down().label("$R_4$")
        d += elm.Ground()
        d += elm.Line().at(u2.in2).right(0.6)
        d += elm.Ground()
        # Vout, R1 down to node B (above U2), B down into (-) of U2; R2 from Vy up and right to B
        Bx = u2.in1[0] + 0.8
        yB = u2.in1[1] + 1.6
        vo = (Bx, u1.out[1])
        d += elm.Line().at(u1.out).to(vo)
        d += elm.Line().at(vo).right(0.7)
        d += elm.Dot().label("$V_{out}$", "right")
        d += elm.Resistor().at(vo).to((Bx, yB)).label("$R_1$")
        d += elm.Line().at((Bx, yB)).to((Bx, u2.in1[1]))
        d += elm.Line().to(u2.in1)
        d += elm.Line().at(vy).to((vy[0], yB))
        d += elm.Resistor().to((Bx, yB)).label("$R_2$")
        d += elm.Dot().at(vo)
        d += elm.Dot().at((Ax, vy[1]))
        d += elm.Label().at((u1.center[0] + 0.2, u1.center[1])).label("U1", color=BLUE)
        d += elm.Label().at((u2.center[0] - 0.2, u2.center[1])).label("U2", color=BLUE)
        if not solution:
            dot(d, A, "A", "left", BLUE)
            dot(d, (Bx, yB), "B", "right", BLUE)
            dot(d, vy, "$V_y$", "top", BLUE)
        else:
            dot(d, A, "$V_A=V_{in}$", "left", RED)
            dot(d, (Bx, yB), "$V_B=0$", "right", RED)
            dot(d, vy, "", "left", GREEN)
            d += elm.Label().at((vy[0] - 0.3, vy[1] - 1.5)).label("$V_y=-\\frac{R_2}{R_1}V_{out}$", loc="right", color=GREEN)
            d += elm.Label().at((Ax + 0.6, vy[1] - 2.6)).label("$V_A=V_y\\,\\frac{R_4}{R_3+R_4}$", loc="right", color=GREEN)
        save(d, f"e50f5349_{'sol' if solution else 'data'}")


# ---------------------------------------------------------------- b0888c44: two inverters + 20k from Vin to Vout
def inv2(solution):
    with schemdraw.Drawing(show=False) as d:
        d.config(fontsize=13, unit=2.5)
        d += elm.Dot(open=True).label("$V_{in}$", "left")
        vin = d.here
        d += elm.Line().right(0.8)
        nin = d.here
        d += elm.Resistor().right().label("$10k$", loc="bottom" if solution else "top")
        n1 = d.here
        u1 = elm.Opamp(leads=True).anchor("in1").at(n1)
        d += u1
        d += elm.Line().at(u1.in2).left(0.5)
        d += elm.Ground()
        # 30k feedback
        d += elm.Line().at(n1).up(2)
        d += elm.Resistor().right(u1.out[0] - n1[0]).label("$30k$")
        d += elm.Line().to(u1.out)
        d += elm.Line().at(u1.out).right(0.6)
        vx = d.here
        d += elm.Resistor().right().label("$40k$", loc="bottom")
        n2 = d.here
        u2 = elm.Opamp(leads=True).anchor("in1").at(n2)
        d += u2
        d += elm.Line().at(u2.in2).left(0.5)
        d += elm.Ground()
        d += elm.Line().at(n2).up(2)
        d += elm.Resistor().right(u2.out[0] - n2[0]).label("$40k$")
        d += elm.Line().to(u2.out)
        d += elm.Line().at(u2.out).right(1)
        vo = d.here
        d += elm.Dot().label("$V_{out}$", "right")
        # 20k from the Vin node to Vout, over the top
        d += elm.Line().at(nin).up(3.6)
        t = d.here
        d += elm.Resistor().to((vo[0], t[1])).label("$20k$")
        d += elm.Line().to(vo)
        if not solution:
            dot(d, vx, "$V_x$", "top", BLUE)
            dot(d, nin, "", "top")
        else:
            dot(d, n1, "", "bottom", RED)
            dot(d, n2, "", "bottom", RED)
            d += elm.Label().at((n1[0] - 0.45, n1[1] + 0.45)).label("0 V", color=RED)
            d += elm.Label().at((n2[0] - 0.45, n2[1] + 0.45)).label("0 V", color=RED)
            dot(d, vx, "", "bottom", GREEN)
            d += elm.Label().at((vx[0] + 0.2, vx[1] - 1.6)).label("$V_x=-3V_{in}$", color=GREEN)
            d += elm.Label().at((vo[0] + 0.3, vo[1] - 0.8)).label("$=3V_{in}$", loc="right", color=GREEN)
            d += elm.Label().at((nin[0] + 1.25, nin[1] + 0.75)).label("$I_1=\\frac{V_{in}}{10k}$ →", color=RED)
            d += elm.Label().at((nin[0] + 3.5, t[1] + 0.8)).label("$I_2=\\frac{V_{in}-3V_{in}}{20k}=-\\frac{V_{in}}{10k}$", color=RED)
            d += elm.Label().at((vin[0] - 0.3, vin[1] - 2.2)).label("$I_{in}=I_1+I_2=0$", loc="right", color=RED)
        save(d, f"b0888c44_{'sol' if solution else 'data'}")


# ---------------------------------------------------------------- 6ea61996: phase-shift oscillator, one section
def phase(solution):
    with schemdraw.Drawing(show=False) as d:
        d.config(fontsize=13, unit=2.2)
        for k in range(3):
            d += elm.Dot(open=k == 0)
            if k == 0:
                start = d.here
                d += elm.Label().at((start[0], start[1] - 0.5)).label("$V_1$", "left")
            d += elm.Inductor().right().label("L")
            n = d.here
            d += elm.Dot()
            d += elm.Resistor().down().label("R")
            d += elm.Ground()
            d += elm.Line().at(n).right(0.8)
            b = flow.Box(w=1.2, h=1).anchor("W").label("A")
            d += b
            d.move_from(b.E, 0, 0)
            if k < 2:
                d += elm.Line().right(0.4)
        end = d.here
        d += elm.Dot().label("$V_{out}$", "right")
        d += elm.Line().at(end).up(2.2)
        d += elm.Line().to((start[0], start[1] + 2.2)).color("gray")
        d += elm.Line().to(start).color("gray")
        if solution:
            d += elm.Label().at((start[0] + 2.5, start[1] - 3.4)).label(
                "$H=\\frac{V_R}{V_{in}}=\\frac{R}{R+j\\omega L}=\\frac{1}{1+j\\omega\\tau}$,  $\\tau=L/R$", color=GREEN)
        save(d, f"6ea61996_{'sol' if solution else 'data'}")


def phasor():
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(5, 3.2))
    ax.annotate("", xy=(1, 0), xytext=(0, 0), arrowprops=dict(arrowstyle="->", color=BLUE, lw=2))
    ax.annotate("", xy=(1, 1.732), xytext=(1, 0), arrowprops=dict(arrowstyle="->", color=RED, lw=2))
    ax.annotate("", xy=(1, 1.732), xytext=(0, 0), arrowprops=dict(arrowstyle="->", color="black", lw=2))
    ax.text(0.5, -0.22, r"$R$", ha="center", color=BLUE, fontsize=13)
    ax.text(1.08, 0.85, r"$\omega L=\sqrt{3}R$", color=RED, fontsize=13)
    ax.text(0.2, 1.05, r"$|R+j\omega L|=2R$", fontsize=13)
    ax.text(0.22, 0.1, r"$60^\circ$", fontsize=13)
    ax.set_xlim(-0.2, 2.2); ax.set_ylim(-0.4, 2); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(r"$\tan\varphi=\omega L/R=\sqrt{3}\Rightarrow\varphi=60^\circ,\ |H|=\frac{R}{2R}=\frac{1}{2}$", fontsize=12)
    fig.savefig(OUT / "6ea61996_phasor.png", dpi=150, bbox_inches="tight", facecolor="white")
    print("saved 6ea61996_phasor")


if __name__ == "__main__":
    for s in (False, True):
        amp2(s)
        inv2(s)
        phase(s)
    phasor()
