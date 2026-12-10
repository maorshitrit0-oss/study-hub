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


# ======================================================================= week 5: BJT DC
def fixed_bias(name, labels, loops=False, re=None, vin_out=False):
    """NPN, RC from VCC, RB from VCC to the base (fixed bias).
    loops=True colours the base loop red and the collector loop green (the two KVL loops of the solution)."""
    cb = RED if loops else "black"
    cc = GREEN if loops else "black"
    with schemdraw.Drawing(show=False) as d:
        d.config(fontsize=13, unit=2.3)
        q = elm.BjtNpn(circle=True).at((0, 0))
        d += q
        d += elm.Resistor().at(q.collector).up().label(labels["RC"], loc="bottom").color(cc)
        top = d.here
        d += elm.Line().up(0.6).color(cc)
        vcc = d.here
        if re:
            d += elm.Resistor().at(q.emitter).down().label(re, loc="bottom").color(cb)
        else:
            d += elm.Line().at(q.emitter).down(0.8).color(cb)
        bot = d.here
        d += elm.Ground()
        d += elm.Line().at(q.base).left(1.0).color(cb)
        bnode = d.here
        d += elm.Resistor().at(bnode).toy(vcc).label(labels["RB"]).color(cb)
        d += elm.Line().to(vcc).color(cb)
        # VCC as a source on the right, from ground up to the top rail
        d += elm.Line().at(vcc).right(2.2).color(cc)
        r = d.here
        d += elm.SourceV().down(vcc[1] - bot[1]).reverse().label(labels["VCC"], loc="bottom").color(cc)
        d += elm.Ground()
        if vin_out:
            d += elm.Line().at(bnode).down(1.2)
            d += elm.Dot(open=True).label("$V_{in}$", "left")
            d += elm.Line().at(q.collector).right(1.0)
            d += elm.Dot(open=True).label("$V_{out}$", "right")
        d += elm.Label().at((q.collector[0] - 0.35, q.collector[1] + 0.1)).label("C", color=BLUE)
        d += elm.Label().at((q.emitter[0] - 0.35, q.emitter[1] - 0.1)).label("E", color=BLUE)
        d += elm.Label().at((q.base[0] - 0.2, q.base[1] + 0.4)).label("B", color=BLUE)
        save(d, name)


def vbb_circuit(name, loops=False):
    cb = RED if loops else "black"
    cc = GREEN if loops else "black"
    with schemdraw.Drawing(show=False) as d:
        d.config(fontsize=13, unit=2.3)
        q = elm.BjtNpn(circle=True).at((0, 0))
        d += q
        d += elm.Resistor().at(q.collector).up().label("$R_C=1k$", loc="bottom").color(cc)
        d += elm.Line().up(0.6).color(cc)
        vcc = d.here
        d += elm.Line().at(q.emitter).down(1.2).color(cb)
        bot = d.here
        d += elm.Ground()
        d += elm.Line().at(q.base).left(0.6).color(cb)
        d += elm.Resistor().left().label("$R_B=10k$").color(cb)
        d += elm.Line().left(0.6).color(cb)
        s0 = d.here
        d += elm.SourceV().down(s0[1] - bot[1]).reverse().label("$V_{BB}=?$", loc="bottom").color(cb)
        d += elm.Ground()
        d += elm.Line().at(vcc).right(2.2).color(cc)
        d += elm.SourceV().down(vcc[1] - bot[1]).reverse().label("$V_{CC}=10V$", loc="bottom").color(cc)
        d += elm.Ground()
        d += elm.Label().at((q.collector[0] - 0.35, q.collector[1] + 0.1)).label("C", color=BLUE)
        d += elm.Label().at((q.emitter[0] - 0.35, q.emitter[1] - 0.1)).label("E", color=BLUE)
        d += elm.Label().at((q.base[0] - 0.2, q.base[1] + 0.4)).label("B", color=BLUE)
        save(d, name)


def week5():
    vbb_circuit("a33e1352_data")
    vbb_circuit("a33e1352_sol", loops=True)
    L = {"RC": "$R_C=560\\Omega$", "VCC": "$V_{CC}=12V$", "RB": "$R_B=100k$"}
    fixed_bias("14ab2b4c_data", L, vin_out=True)
    fixed_bias("14ab2b4c_sol", L, loops=True)
    fixed_bias("14ab2b4c_re", L, loops=True, re="$R_E=100\\Omega$")
    # 9ab74ccd: divider bias
    with schemdraw.Drawing(show=False) as d:
        d.config(fontsize=13, unit=2.3)
        q = elm.BjtNpn(circle=True).at((0, 0))
        d += q
        d += elm.Resistor().at(q.collector).up().label("$R_C=5k$", loc="bottom")
        top = d.here
        d += elm.Vdd().label("$V_{CC}=10V$")
        d += elm.Resistor().at(q.emitter).down().label("$R_E=1k$", loc="bottom")
        d += elm.Ground()
        d += elm.Line().at(q.base).left(1.6)
        b = d.here
        d += elm.Dot()
        d += elm.Resistor().up(top[1] - b[1]).label("$R_{B1}=150k$")
        d += elm.Vdd().label("$V_{CC}$")
        d += elm.Resistor().at(b).down().label("$R_{B2}=150k$")
        d += elm.Ground()
        save(d, "9ab74ccd_data")
    with schemdraw.Drawing(show=False) as d:  # Thevenin equivalent of the base divider
        d.config(fontsize=13, unit=2.3)
        q = elm.BjtNpn(circle=True).at((0, 0))
        d += q
        d += elm.Resistor().at(q.collector).up().label("$R_C=5k$", loc="bottom")
        d += elm.Vdd().label("$V_{CC}=10V$")
        d += elm.Resistor().at(q.emitter).down().label("$R_E=1k$", loc="bottom")
        bot = d.here
        d += elm.Ground()
        d += elm.Resistor().at(q.base).left().label("$R_{TH}=75k$").color(RED)
        s0 = d.here
        d += elm.SourceV().down(s0[1] - bot[1]).reverse().label("$V_{TH}=5V$", loc="bottom").color(RED)
        d += elm.Ground()
        save(d, "9ab74ccd_thevenin")
    with schemdraw.Drawing(show=False) as d:  # saturation model: VBE=0.7 V and VCE(sat)=0.2 V as sources
        d.config(fontsize=13, unit=2.3)
        d += elm.Ground()
        d += elm.SourceV().up().label("$V_{TH}=5V$")
        d += elm.Resistor().right().label("$R_{TH}=75k$")
        d += elm.Dot().label("B", "top")
        d += elm.SourceV().right().reverse().label("$V_{BE}=0.7V$")
        e = d.here
        d += elm.Dot().label("E", "bottom")
        d += elm.Resistor().down().label("$R_E=1k$")
        d += elm.Ground()
        d += elm.SourceV().at(e).up(2.6).label("$V_{CE(sat)}=0.2V$", loc="bottom").color(GREEN)
        d += elm.Dot().label("C", "left")
        d += elm.Resistor().up().label("$R_C=5k$")
        d += elm.Vdd().label("$V_{CC}=10V$")
        save(d, "9ab74ccd_sat")

# ======================================================================= week 6: amplifiers (DC + small signal)
def thevenin_bjt(name, rc, vcc, re, rth, vth):
    with schemdraw.Drawing(show=False) as d:
        d.config(fontsize=13, unit=2.3)
        q = elm.BjtNpn(circle=True).at((0, 0))
        d += q
        d += elm.Resistor().at(q.collector).up().label(rc, loc="bottom")
        d += elm.Vdd().label(vcc)
        d += elm.Resistor().at(q.emitter).down().label(re, loc="bottom")
        bot = d.here
        d += elm.Ground()
        d += elm.Resistor().at(q.base).left().label(rth).color(RED)
        s0 = d.here
        d += elm.SourceV().down(s0[1] - bot[1]).reverse().label(vth, loc="bottom").color(RED)
        d += elm.Ground()
        save(d, name)


def small_signal(name, src, rsig, rb, rin_lbl, ctrl, cs_lbl, loads, out_lbl="$v_o$", follower=False):
    """Small-signal model: source + Rsig -> input node; RB and the input resistance (r_pi, or open gate) to ground;
    dependent current source + loads at the output node. follower=True: r_pi from B to E, output at E (CC)."""
    with schemdraw.Drawing(show=False) as d:
        d.config(fontsize=13, unit=2.2)
        d += elm.Ground()
        d += elm.SourceSin().up().label(src)
        d += elm.Resistor().right().label(rsig)
        b = d.here
        d += elm.Dot().label("B" if "pi" in (rin_lbl or "") or follower else "G", "top")
        d += elm.Resistor().at(b).down().label(rb, loc="bottom")
        d += elm.Ground()
        if follower:
            d += elm.Line().at(b).right(1.6)
            d += elm.Resistor().right().label(rin_lbl)
            e = d.here
            d += elm.Dot().label("E", "top")
            d += elm.SourceControlledI().at(e).down().reverse().label(cs_lbl, loc="bottom").color(BLUE)
            d += elm.Ground()
            d += elm.Line().at(e).right(2.2)
            o = d.here
            for k, rl in enumerate(loads):
                d += elm.Resistor().at(o).down().label(rl, loc="bottom")
                d += elm.Ground()
            d += elm.Line().at(o).right(1.0)
            d += elm.Dot(open=True).label(out_lbl, "right")
            d += elm.Label().at((e[0] - 1.5, e[1] + 0.9)).label(ctrl, color=BLUE)
            save(d, name)
            return
        d += elm.Line().at(b).right(3.6)
        x = d.here
        if rin_lbl:
            d += elm.Resistor().down().label(rin_lbl, loc="top").label(["+", ctrl, "−"], loc="bottom", color=BLUE)
        else:
            d += elm.Gap().down().label(["+", ctrl, "−"])
        d += elm.Ground()
        d += elm.Line().at(x).right(0.01).color("white")
        o0 = (x[0] + 4.0, x[1])
        d += elm.SourceControlledI().at(o0).down().label(cs_lbl, loc="bottom").color(BLUE)
        d += elm.Ground()
        d += elm.Line().at(o0).right(2.6)
        for k, rl in enumerate(loads):
            d += elm.Resistor().at((o0[0] + 2.6 * (k + 1), o0[1])).down().label(rl, loc="bottom")
            d += elm.Ground()
            if k + 1 < len(loads):
                d += elm.Line().at((o0[0] + 2.6 * (k + 1), o0[1])).right(2.6)
        d += elm.Line().at((o0[0] + 2.6 * len(loads), o0[1])).right(0.8)
        d += elm.Dot(open=True).label(out_lbl, "right")
        d += elm.Label().at((o0[0] - 0.3, o0[1] + 0.4)).label("C" if rin_lbl else "D", color="black")
        save(d, name)


def mos_dc(name):
    with schemdraw.Drawing(show=False) as d:
        d.config(fontsize=13, unit=2.3)
        m = elm.NFet().reverse().at((0, 0))  # gate on the left
        d += m
        d += elm.Resistor().at(m.drain).up().label("$R_D=10k$", loc="bottom")
        top = d.here
        d += elm.Vdd().label("$V_{DD}=6V$")
        d += elm.Resistor().at(m.source).down().label("$R_S=10k$", loc="bottom")
        d += elm.Ground()
        d += elm.Line().at(m.gate).left(1.4)
        g = d.here
        d += elm.Dot()
        d += elm.Resistor().up(top[1] - g[1]).label("$R_{G1}=20M$")
        d += elm.Vdd().label("$V_{DD}$")
        d += elm.Resistor().at(g).down().label("$R_{G2}=20M$")
        d += elm.Ground()
        d += elm.Label().at((g[0] - 0.3, g[1] + 0.5)).label("$V_G=3V$", color=RED, loc="left")
        d += elm.Label().at((m.source[0] + 0.3, m.source[1] - 0.2)).label("$V_S=10k\\cdot I_D$", color=RED, loc="right")
        d += elm.Label().at((m.drain[0] + 0.3, m.drain[1] + 0.2)).label("$V_D=6-10k\\cdot I_D$", color=GREEN, loc="right")
        save(d, name)


def week6():
    thevenin_bjt("19f1cd14_dc", "$R_C=43k$", "$+12V$", "$R_E=13k$", "$R_{TH}=75k$", "$V_{TH}=3V$")
    small_signal("19f1cd14_ac", "$v_s$", "$R_S=100\\Omega$", "$R_1\\|R_2$", "$r_\\pi$", "$v_\\pi$",
                 "$g_mv_\\pi$", ["$R_C=43k$", "$R_3=100k$"])
    small_signal("107bdb61_ac", "$v_{sig}$", "$R_{sig}$", "$R_B$", "$r_\\pi$", "$v_\\pi$",
                 "$g_mv_\\pi$", ["$R_L$"], follower=True)
    mos_dc("31ee18d8_dc")
    small_signal("31ee18d8_ac", "$v_{sig}$", "$R_{sig}=100k$", "$R_G=10M$", None, "$v_{gs}$",
                 "$g_mv_{gs}$", ["$R_D=10k$", "$R_L=10k$"])


if __name__ == "__main__":
    for s in (False, True):
        amp2(s)
        inv2(s)
        phase(s)
    phasor()
    week5()
    week6()
