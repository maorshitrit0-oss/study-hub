"""Digital electronic circuits – practice exam 1 in the course format (his request 13/12/2026): computer MCQ, 11
questions, 90 min, open non-electronic material, the best 10 count (reservist: the best 8). The exam is in English, so
the questions are in English; the full worked method is in Hebrew (his rule: MCQ always with the full method, he writes
it in the notebook). Every question is a twin of an example solved in lectures 2–8 / practices 1–7, numbers changed and
checked in Python. Writes chapters/digital_mock1_1312.json = [{ord, title, topic, question_md, solution_md}]."""
import json
from pathlib import Path

HEAD = ("**🎯 Practice exam 1 – Digital Electronic Circuits** · 90 min · 11 questions · חומר פתוח לא אלקטרוני · "
        "נספרות 10 הטובות (🪖 אצלך: 8 הטובות).\n\n"
        "> ✍️ לפתור במחברת עם שעון: כ-8 דקות לשאלה. רק אחרי שיש לך תשובה – לבחור, ואז לקרוא את הדרך המלאה.\n\n")

Q = []


def add(k, topic, twin, stem, opts, ans, hints, method, notebook):
    letters = "אבגד"
    q = (HEAD if k == 1 else "") + f"### Question {k}\n> 📌 תאום של: {twin}\n\n" + stem.strip() + "\n\n" + \
        "\n".join(f"**{letters[i]}.** {o}" for i, o in enumerate(opts))
    sol = "\n\n".join(f"💡 רמז {i + 1}: {h}" for i, h in enumerate(hints)) + \
        f"\n\nהתשובה: **{ans}**\n\n" + method.strip() + "\n\n## ✍️ כך כותבים את זה במחברת\n" + notebook.strip() + "\n"
    Q.append(dict(title=f"🎯 מבחן תרגול 1 · שאלה {k} (10 נק') · {topic}", topic=topic, question_md=q, solution_md=sol))


# 1 ---------------------------------------------------------------- noise margins (L2, P2 ex. 1)
add(1, "שולי רעש", "תרגיל 1 בתרגול 2 (שולי רעש ושרשרת שערים)",
    r"""A logic family has $V_{OH}=4.8\ \text{V}$, $V_{OL}=0.3\ \text{V}$, $V_{IH}=3.0\ \text{V}$, $V_{IL}=1.4\ \text{V}$.
Find the low and high noise margins. What is the largest noise voltage that may be added to a LOW output so that the next gate in the chain is still guaranteed to read a logic 0?""",
    [r"$NM_L=1.8\ \text{V}$, $NM_H=1.1\ \text{V}$; largest noise $1.8\ \text{V}$",
     r"$NM_L=1.1\ \text{V}$, $NM_H=1.8\ \text{V}$; largest noise $1.1\ \text{V}$",
     r"$NM_L=1.1\ \text{V}$, $NM_H=1.8\ \text{V}$; largest noise $1.6\ \text{V}$",
     r"$NM_L=1.4\ \text{V}$, $NM_H=1.8\ \text{V}$; largest noise $1.4\ \text{V}$"],
    "ב",
    ["כל שולי רעש = (מה שהשער מוציא) פחות (מה שהשער הבא דורש), באותה רמה לוגית.",
     r"מוצא נמוך $V_{OL}$ צריך להישאר מתחת ל-$V_{IL}$ של השער הבא."],
    r"""**נוסחה (הרצאה 2):**
$$NM_L=V_{IL}-V_{OL},\qquad NM_H=V_{OH}-V_{IH}$$
**הצבה:**
$$NM_L=1.4-0.3=1.1\ \text{V},\qquad NM_H=4.8-3.0=1.8\ \text{V}$$
**הרעש המרבי על מוצא נמוך:** המתח בכניסת השער הבא הוא $V_{OL}+v_n$, וצריך $V_{OL}+v_n\le V_{IL}$:
$$v_n\le V_{IL}-V_{OL}=NM_L=1.1\ \text{V}$$
**למה לא האחרות:** א – הפכו בין $NM_L$ ל-$NM_H$. ג – $1.6=V_{IH}-V_{IL}$ זה רוחב האזור הלא מוגדר, לא שולי רעש. ד – $1.4$ זה $V_{IL}$ עצמו, בלי להחסיר את $V_{OL}$.""",
    r"""1. $NM_L=V_{IL}-V_{OL}=1.1$ V, $NM_H=V_{OH}-V_{IH}=1.8$ V.
2. מוצא נמוך + רעש $\le V_{IL}$ ← $v_{n,max}=NM_L=1.1$ V ← **ב**.""")

# 2 ---------------------------------------------------------------- ring oscillator (L2, P2 ex. 3)
add(2, "מתנד טבעת", "תרגיל 3 בתרגול 2 ומתנד הטבעת מהרצאה 2",
    r"""A ring oscillator built of 7 identical inverters oscillates at $125\ \text{MHz}$.
What is the oscillation frequency of a ring oscillator built of 9 inverters of the same type?""",
    [r"$160.7\ \text{MHz}$", r"$194.4\ \text{MHz}$", r"$48.6\ \text{MHz}$", r"$97.2\ \text{MHz}$"],
    "ד",
    [r"קודם מוצאים את $t_p$ של מהפך אחד מהטבעת של 7.",
     r"$T=2Nt_p$: האות עובר את הטבעת פעמיים בכל מחזור (פעם עולה, פעם יורד)."],
    r"""**נוסחה (הרצאה 2):**
$$T=2Nt_p,\qquad f=\frac{1}{2Nt_p}$$
**שלב 1 – $t_p$ מהטבעת של 7:**
$$t_p=\frac{1}{2Nf}=\frac{1}{2\cdot7\cdot125\cdot10^{6}}=0.571\ \text{ns}$$
**שלב 2 – טבעת של 9:**
$$f_9=\frac{1}{2\cdot9\cdot0.571\cdot10^{-9}}=97.2\ \text{MHz}$$
**בדיקה מהירה:** $f\propto\frac1N$ ← $f_9=125\cdot\frac79=97.2\ \text{MHz}$ ✔
**למה לא האחרות:** א – הכפילו ב-$\frac97$ במקום ב-$\frac79$ (יותר מהפכים = יותר איטי). ב – שכחו את ה-2 ($f=\frac{1}{Nt_p}$). ג – לקחו $4N$.""",
    r"""1. $t_p=\frac{1}{2\cdot7\cdot125M}=0.571$ ns.
2. $f_9=\frac{1}{2\cdot9\cdot0.571n}=97.2$ MHz ← **ד**.""")

# 3 ---------------------------------------------------------------- dynamic power (L2, P2 ex. 4)
add(3, "הספק דינמי", "תרגיל 4 בתרגול 2 (הספק דינמי במעבד)",
    r"""In a processor the total switched capacitance is $C=0.8\ \text{nF}$ and the clock is $f=2.5\ \text{GHz}$ (every node charges and discharges once per cycle).
Find the dynamic power at $V_{DD}=1.2\ \text{V}$, and the percentage of dynamic power saved when $V_{DD}$ is lowered to $0.9\ \text{V}$ (same $C$ and $f$).""",
    [r"$2.40\ \text{W}$; $25\%$ saved", r"$1.44\ \text{W}$; $43.75\%$ saved",
     r"$2.88\ \text{W}$; $43.75\%$ saved", r"$2.88\ \text{W}$; $25\%$ saved"],
    "ג",
    [r"$P=CV_{DD}^2f$ – המתח בריבוע.",
     r"החיסכון באחוזים: $1-\left(\frac{0.9}{1.2}\right)^2$."],
    r"""**נוסחה (הרצאה 2):**
$$P_{dyn}=CV_{DD}^2f$$
**הצבה ב-$1.2\ \text{V}$:**
$$P=0.8\cdot10^{-9}\cdot1.2^2\cdot2.5\cdot10^{9}=0.8\cdot1.44\cdot2.5=2.88\ \text{W}$$
**ב-$0.9\ \text{V}$:**
$$P=0.8\cdot0.81\cdot2.5=1.62\ \text{W}$$
**חיסכון:**
$$1-\frac{1.62}{2.88}=1-\left(\frac{0.9}{1.2}\right)^2=1-0.5625=43.75\%$$
💡 הורדה של 25% במתח חוסכת כמעט 44% בהספק – בגלל הריבוע. זה הרעיון מההרצאה: הדרך היעילה ביותר להוריד הספק היא להוריד מתח.
**למה לא האחרות:** א, ד – בלי ריבוע ($CVf$, וחיסכון ליניארי 25%). ב – לקחו $\frac12CV^2f$ (זו האנרגיה שנאגרת בקבל, אבל מהספק נלקח $CV^2$ בכל מחזור).""",
    r"""1. $P=CV^2f=0.8n\cdot1.44\cdot2.5G=2.88$ W.
2. $P'=0.8n\cdot0.81\cdot2.5G=1.62$ W ← חיסכון $43.75\%$ ← **ג**.""")

# 4 ---------------------------------------------------------------- BJT inverter (L4, P4 ex. 1)
add(4, "מהפך ביפולרי", "תרגיל 1 בתרגול 4 והמהפך הביפולרי מהרצאה 4",
    r"""An NPN inverter: $V_{CC}=5\ \text{V}$, $R_C=2\ \text{k}\Omega$, $R_B=20\ \text{k}\Omega$ between the input and the base, $\beta=40$, $V_{BE(on)}=0.7\ \text{V}$, $V_{CE(sat)}=0.2\ \text{V}$.
Find $V_{IH}$ (the input at the edge of saturation) and the high noise margin $NM_H$ (for a chain of identical inverters).""",
    [r"$V_{IH}=1.9\ \text{V}$, $NM_H=3.1\ \text{V}$", r"$V_{IH}=0.7\ \text{V}$, $NM_H=4.3\ \text{V}$",
     r"$V_{IH}=1.2\ \text{V}$, $NM_H=3.8\ \text{V}$", r"$V_{IH}=1.9\ \text{V}$, $NM_H=1.7\ \text{V}$"],
    "א",
    [r"בקצה הרוויה $V_{CE}=V_{CE(sat)}=0.2$ V, ועדיין $I_C=\beta I_B$.",
     r"$V_{IH}=V_{BE}+I_BR_B$, ו-$V_{OH}=V_{CC}$ (בקטעון אין זרם ב-$R_C$)."],
    r"""**שלב 1 – הזרם בקצה הרוויה:**
$$I_C=\frac{V_{CC}-V_{CE(sat)}}{R_C}=\frac{5-0.2}{2\ \text{k}}=2.4\ \text{mA},\qquad I_B=\frac{I_C}{\beta}=\frac{2.4\ \text{mA}}{40}=60\ \mu\text{A}$$
**שלב 2 – מתח הכניסה:**
$$V_{IH}=V_{BE}+I_BR_B=0.7+60\ \mu\text{A}\cdot20\ \text{k}\Omega=0.7+1.2=1.9\ \text{V}$$
**שלב 3 – שולי הרעש:** בקטעון ($V_{in}<0.7$) אין זרם ← $V_{OH}=V_{CC}=5\ \text{V}$:
$$NM_H=V_{OH}-V_{IH}=5-1.9=3.1\ \text{V}$$
(לשם השלמה: $V_{IL}=0.7$, $V_{OL}=0.2$ ← $NM_L=0.5\ \text{V}$; השיפוע בתחום הפעיל $-\beta\frac{R_C}{R_B}=-4$.)
**למה לא האחרות:** ב – $0.7$ זה $V_{IL}$ (קצה הקטעון). ג – שכחו את $V_{BE}$. ד – החסירו $V_{IH}-V_{CE(sat)}$ במקום $V_{OH}-V_{IH}$.""",
    r"""1. $I_C=\frac{4.8}{2k}=2.4$ mA, $I_B=60\ \mu$A.
2. $V_{IH}=0.7+0.06m\cdot20k=1.9$ V.
3. $NM_H=5-1.9=3.1$ V ← **א**.""")

# 5 ---------------------------------------------------------------- NMOS + resistor (L4 board example, P4 ex. 2)
add(5, "מהפך NMOS עם נגד", "הדוגמה מהלוח בהרצאה 4 ותרגיל 2 בתרגול 4",
    r"""A resistive-load NMOS inverter: $V_{DD}=5\ \text{V}$, $R_D=2\ \text{k}\Omega$, $V_t=1\ \text{V}$, $k_n'\frac{W}{L}=1\ \text{mA/V}^2$ (square law, $\lambda=0$, no body effect).
Find the noise margins $NM_L$ and $NM_H$ (for a chain of identical inverters).""",
    [r"$NM_L=0.87\ \text{V}$, $NM_H=1.35\ \text{V}$", r"$NM_L=1.50\ \text{V}$, $NM_H=1.92\ \text{V}$",
     r"$NM_L=0.91\ \text{V}$, $NM_H=1.92\ \text{V}$", r"$NM_L=0.91\ \text{V}$, $NM_H=2.44\ \text{V}$"],
    "ג",
    [r"$V_{OH}=V_{DD}$ (הטרנזיסטור כבוי). $V_{OL}$: כניסה $=V_{DD}$, טריודה, משווים זרם נגד = זרם טרנזיסטור.",
     r"$V_{IL}$: רוויה ושיפוע $-1$. $V_{IH}$: טריודה ושיפוע $-1$ – גוזרים את משוואת הזרמים לפי $V_I$.",
     r"נוח לעבוד עם $R_Dk_n=2\ \text{V}^{-1}$."],
    r"""**משוואת המעגל:** $\frac{V_{DD}-V_O}{R_D}=I_D$, ועם $R_Dk_n=2$:
- רוויה: $5-V_O=\frac{2}{2}(V_I-1)^2=(V_I-1)^2$
- טריודה: $5-V_O=2\left[(V_I-1)V_O-\tfrac12V_O^2\right]$

**$V_{OH}$:** $V_I<V_t$ ← אין זרם ← $V_{OH}=5\ \text{V}$.

**$V_{OL}$** ($V_I=5$, טריודה):
$$5-V_O=2\left[4V_O-\tfrac12V_O^2\right]=8V_O-V_O^2\ \Rightarrow\ V_O^2-9V_O+5=0$$
$$V_{OL}=\frac{9-\sqrt{61}}{2}=0.595\ \text{V}$$
בדיקה: $V_{DS}=0.595<V_{GS}-V_t=4$ ← טריודה ✔

**$V_{IL}$** (רוויה): $\frac{dV_O}{dV_I}=-2(V_I-1)=-1\Rightarrow V_{IL}=1.5\ \text{V}$ ($V_O=4.75$, בדיקה: $4.75>0.5$ ← רוויה ✔).

**$V_{IH}$** (טריודה): גוזרים לפי $V_I$ ומציבים $\frac{dV_O}{dV_I}=-1$:
$$1=2\left[V_O-(V_I-1)+V_O\right]\ \Rightarrow\ V_I-1=2V_O-0.5$$
מציבים חזרה:
$$5-V_O=2\left[(2V_O-0.5)V_O-\tfrac12V_O^2\right]=3V_O^2-V_O\ \Rightarrow\ V_O=\sqrt{5/3}=1.29\ \text{V}$$
$$V_{IH}=2(1.29)+0.5=3.08\ \text{V}$$
(בדיקה: $V_{DS}=1.29<V_{IH}-1=2.08$ ← טריודה ✔)

**שולי רעש:**
$$NM_L=V_{IL}-V_{OL}=1.5-0.595=0.91\ \text{V},\qquad NM_H=V_{OH}-V_{IH}=5-3.08=1.92\ \text{V}$$
**למה לא האחרות:** א – אלה התוצאות של הדוגמה מההרצאה עם $R=1\ \text{k}\Omega$ (לא הנתונים כאן). ב – $1.5$ זה $V_{IL}$ ולא $NM_L$. ד – $2.44=5-V_M$ ($V_M=2.56$): לקחו את נקודת המיתוג במקום $V_{IH}$.""",
    r"""1. $R_Dk_n=2$; $V_{OH}=5$.
2. $V_{OL}$: $V_O^2-9V_O+5=0$ ← $0.595$ V (טריודה ✔).
3. $V_{IL}$: $-2(V_I-1)=-1$ ← $1.5$ V.
4. $V_{IH}$: $V_I-1=2V_O-0.5$, $3V_O^2=5$ ← $V_O=1.29$, $V_{IH}=3.08$ V.
5. $NM_L=0.91$, $NM_H=1.92$ ← **ג**.""")

# 6 ---------------------------------------------------------------- enhancement load + body effect (L4–L5, P4 ex. 3)
add(6, "עומס Enhancement ואפקט המצע", "המהפך עם עומס Enhancement מהרצאה 4 ואפקט המצע מהרצאה 5 (VOH יורד מ-4 ל-3.6 V)",
    r"""An NMOS inverter with an enhancement load (load gate tied to its drain at $V_{DD}=5\ \text{V}$). Both transistors have $V_{t0}=1\ \text{V}$. All bodies are tied to ground; body-effect parameters: $\gamma=0.5\ \sqrt{\text{V}}$, $2|\phi_f|=0.6\ \text{V}$.
Find $V_{OH}$ (driver off) including the body effect of the load.""",
    [r"$5.00\ \text{V}$", r"$3.39\ \text{V}$", r"$4.00\ \text{V}$", r"$3.00\ \text{V}$"],
    "ב",
    [r"בלי אפקט מצע: $V_{OH}=V_{DD}-V_t$ – העומס נכבה כש-$V_{GS}$ יורד ל-$V_t$.",
     r"הסורס של העומס הוא המוצא, והמצע באדמה ← $V_{SB}=V_{OH}$, ולכן $V_t$ של העומס עולה.",
     r"המשוואה $V_{OH}=V_{DD}-V_t(V_{OH})$ נפתרת באיטרציות (או בהצבת $u=\sqrt{0.6+V_{OH}}$)."],
    r"""**שלב 1 – הרעיון:** כשהדרייבר כבוי, העומס ממשיך לטעון את המוצא עד שהוא נכבה: $V_{GS2}=V_{DD}-V_{OH}=V_{t2}$, ולכן
$$V_{OH}=V_{DD}-V_{t2}$$
**שלב 2 – אפקט המצע (הרצאה 5):** הסורס של $Q_2$ הוא המוצא, המצע ב-$0$ ← $V_{SB}=V_{OH}$:
$$V_{t2}=V_{t0}+\gamma\left(\sqrt{2|\phi_f|+V_{SB}}-\sqrt{2|\phi_f|}\right)$$
**שלב 3 – המשוואה:**
$$V_{OH}=5-1-0.5\left(\sqrt{0.6+V_{OH}}-\sqrt{0.6}\right)$$
**איטרציות** (מתחילים מ-$4$):
- $V_{OH}=4$: $\sqrt{4.6}=2.145$ ← $V_t=1+0.5(2.145-0.775)=1.685$ ← $V_{OH}=3.315$
- $V_{OH}=3.315$: $\sqrt{3.915}=1.979$ ← $V_t=1.602$ ← $V_{OH}=3.398$
- $V_{OH}=3.398$: $\sqrt{3.998}=1.999$ ← $V_t=1.612$ ← $V_{OH}=3.388$
- מתכנס: $V_{OH}\approx3.39\ \text{V}$, עם $V_{t2}\approx1.61\ \text{V}$.

**בדיקה:** $1.61=1+0.5(\sqrt{3.99}-0.775)=1+0.5(1.997-0.775)=1.611$ ✔
💡 זה בדיוק מה שהמרצה הראה: בלי אפקט מצע $V_{OH}=4$, ועם אפקט מצע המוצא הגבוה יורד (בהרצאה ל-$3.6$, כאן ל-$3.39$ עם הנתונים האלה) ומקטין את $NM_H$.
**למה לא האחרות:** א – $V_{DD}$ מלא מתקבל רק בעומס Depletion. ג – $V_{DD}-V_{t0}$ בלי אפקט המצע. ד – הפחיתו $2V_{t0}$.""",
    r"""1. $V_{OH}=V_{DD}-V_{t2}$, $V_{SB2}=V_{OH}$.
2. $V_{OH}=4-0.5(\sqrt{0.6+V_{OH}}-0.775)$.
3. איטרציות: $3.315\to3.398\to3.388$ ← $V_{OH}=3.39$ V ← **ב**.""")

# 7 ---------------------------------------------------------------- depletion load (L4–L5, P4 ex. 4)
add(7, "עומס Depletion", "תרגיל 4 בתרגול 4 (מהפך NMOS עם עומס Depletion)",
    r"""An NMOS inverter with a depletion load: the load has $V_{t2}=-1.5\ \text{V}$ and its gate is tied to its source (the output), so $V_{GS2}=0$. The driver has $V_{t1}=0.8\ \text{V}$, $\frac{k_{n1}}{k_{n2}}=5$, $V_{DD}=3.3\ \text{V}$. Ignore the body effect.
Find $V_{OH}$ and $V_{OL}$ (input $=V_{DD}$).""",
    [r"$V_{OH}=2.5\ \text{V}$, $V_{OL}=0.09\ \text{V}$", r"$V_{OH}=3.3\ \text{V}$, $V_{OL}=0.19\ \text{V}$",
     r"$V_{OH}=3.3\ \text{V}$, $V_{OL}=0\ \text{V}$", r"$V_{OH}=3.3\ \text{V}$, $V_{OL}=0.09\ \text{V}$"],
    "ד",
    [r"עם $V_{GS2}=0>V_{t2}$ העומס תמיד מוליך – הוא מושך את המוצא עד שהזרם מתאפס.",
     r"ב-$V_{OL}$: העומס ברוויה (זרם קבוע $\tfrac12k_{n2}V_{t2}^2$), הדרייבר בטריודה."],
    r"""**$V_{OH}$:** $Q_1$ כבוי. $Q_2$ מוליך גם ב-$V_{GS}=0$ (כי $V_{t2}<0$), ולכן הזרם מתאפס רק כש-$V_{DS2}=0$:
$$V_{OH}=V_{DD}=3.3\ \text{V}$$
**$V_{OL}$:** $V_{DS2}=3.3-V_O$ גדול מ-$V_{GS2}-V_{t2}=1.5$ ← $Q_2$ ברוויה:
$$I_{D2}=\tfrac12k_{n2}(0-(-1.5))^2=1.125\,k_{n2}$$
$Q_1$ בטריודה ($V_{GS1}-V_{t1}=2.5$):
$$5k_{n2}\left[2.5V_O-\tfrac12V_O^2\right]=1.125\,k_{n2}\ \Rightarrow\ 2.5V_O^2-12.5V_O+1.125=0$$
$$V_{OL}=\frac{12.5-\sqrt{156.25-11.25}}{5}=\frac{12.5-12.042}{5}=0.092\ \text{V}$$
**בדיקות:** $V_{DS1}=0.09<2.5$ ← טריודה ✔; $V_{DS2}=3.21>1.5$ ← רוויה ✔
**למה לא האחרות:** א – $V_{OH}=V_{DD}-V_{t1}$ שייך לעומס Enhancement, לא Depletion. ב – שכחו את ה-$\tfrac12$ בזרם הרוויה ($I_{D2}=2.25k_{n2}$ נותן $0.19$). ג – $V_{OL}=0$ רק ב-CMOS; כאן זורם זרם סטטי ולכן $V_{OL}>0$.""",
    r"""1. $V_{OH}=V_{DD}=3.3$ V (עומס Depletion מוליך עד $V_{DS2}=0$).
2. $I_{D2}=\tfrac12k_2(1.5)^2=1.125k_2$.
3. $5[2.5V_O-\tfrac12V_O^2]=1.125$ ← $V_{OL}=0.092$ V ← **ד**.""")

# 8 ---------------------------------------------------------------- CMOS switching threshold (L5, P1, P6)
add(8, "נקודת המיתוג של מהפך CMOS", "המהפך הסימטרי מתרגול 6 ועקומת ה-VTC של CMOS מהרצאה 5 ותרגול 1",
    r"""A CMOS inverter: $V_{DD}=3.3\ \text{V}$, $V_{tn}=|V_{tp}|=0.6\ \text{V}$, $\mu_n=3\mu_p$, same $C_{ox}$ and $L$, and $W_p=W_n$ (not sized). Square law, $\lambda=0$.
Find the switching threshold $V_M$ (the point $V_{in}=V_{out}$).""",
    [r"$1.37\ \text{V}$", r"$1.65\ \text{V}$", r"$1.93\ \text{V}$", r"$1.13\ \text{V}$"],
    "א",
    [r"ב-$V_M$ שני הטרנזיסטורים ברוויה ← משווים את שני זרמי הרוויה.",
     r"מוציאים שורש: $\sqrt{k_n}(V_M-V_{tn})=\sqrt{k_p}(V_{DD}-V_M-|V_{tp}|)$, עם $r=\sqrt{k_p/k_n}$."],
    r"""**שלב 1 – שוויון זרמים ב-$V_M$ (שניהם ברוויה):**
$$\tfrac12k_n(V_M-V_{tn})^2=\tfrac12k_p(V_{DD}-V_M-|V_{tp}|)^2$$
**שלב 2 – שורש ובידוד:** עם $r=\sqrt{k_p/k_n}$:
$$V_M=\frac{V_{tn}+r\,(V_{DD}-|V_{tp}|)}{1+r}$$
**שלב 3 – הצבה:** $W_p=W_n$, $\mu_n=3\mu_p$ ← $\frac{k_p}{k_n}=\frac13$ ← $r=\sqrt{1/3}=0.577$:
$$V_M=\frac{0.6+0.577\cdot2.7}{1.577}=\frac{0.6+1.559}{1.577}=1.37\ \text{V}$$
**בדיקה:** $V_{GS,n}-V_{tn}=0.77$, $|V_{GS,p}|-|V_{tp}|=3.3-1.37-0.6=1.33$; $\frac{0.77}{1.33}=0.577=r$ ✔
💡 ה-NMOS חזק יותר ← הוא "מושך" את נקודת המיתוג מתחת ל-$V_{DD}/2$. כדי לקבל $V_M=V_{DD}/2=1.65$ צריך $K_n=K_p$, כלומר $W_p=3W_n$ (תרגול 6).
**למה לא האחרות:** ב – $V_{DD}/2$ נכון רק לתכנון סימטרי. ג – הפכו את $r$ ($\sqrt3$ במקום $\sqrt{1/3}$). ד – שכחו את השורש ($r=\frac13$).""",
    r"""1. שניהם ברוויה: $k_n(V_M-0.6)^2=k_p(2.7-V_M)^2$.
2. $r=\sqrt{1/3}=0.577$.
3. $V_M=\frac{0.6+0.577\cdot2.7}{1.577}=1.37$ V ← **א**.""")

# 9 ---------------------------------------------------------------- tPHL (L6)
add(9, "זמן השהייה tPHL", "הפיתוח של זמן הפריקה בהרצאה 6 (פריקה בשני תחומים והקירוב 1.6C/(k·VDD))",
    r"""A CMOS inverter drives $C_L=50\ \text{fF}$. $V_{DD}=2.5\ \text{V}$, $V_{tn}=0.5\ \text{V}$, $k_n'=120\ \mu\text{A/V}^2$, $(W/L)_n=2$.
The input switches from $0$ to $V_{DD}$ instantly. Estimate $t_{PHL}$ (output falls from $V_{DD}$ to $V_{DD}/2$).""",
    [r"$67\ \text{ps}$", r"$134\ \text{ps}$", r"$267\ \text{ps}$", r"$13.4\ \text{ps}$"],
    "ב",
    [r"שימו לב ש-$V_t=0.5=0.2V_{DD}$ – זה בדיוק התנאי של הקירוב מההרצאה.",
     r"$t_{PHL}\approx\frac{1.6\,C}{k_n'(W/L)_nV_{DD}}$."],
    r"""**הנוסחה המדויקת (הרצאה 6):** פריקה בשני תחומים – רוויה ואז טריודה:
$$t_{PHL}=\frac{2C}{k_n'(W/L)_n(V_{DD}-V_t)}\left[\frac{V_t}{V_{DD}-V_t}+\frac12\ln\left(\frac{3V_{DD}-4V_t}{V_{DD}}\right)\right]$$
**הצבה:** $k_n'(W/L)_n=240\ \mu\text{A/V}^2$, $V_{DD}-V_t=2$:
$$t_{PHL}=\frac{2\cdot50\ \text{f}}{240\ \mu\cdot2}\left[\frac{0.5}{2}+\frac12\ln\frac{7.5-2}{2.5}\right]=208.3\ \text{ps}\cdot\left[0.25+0.394\right]=134\ \text{ps}$$
**בקירוב (כי $V_t=0.2V_{DD}$):**
$$t_{PHL}\approx\frac{1.6\,C}{k_n'(W/L)_nV_{DD}}=\frac{1.6\cdot50\ \text{f}}{240\ \mu\cdot2.5}=133\ \text{ps}$$
שתי הדרכים נותנות $\approx134\ \text{ps}$ ✔ (שיטת ממוצע הזרמים עם $1.7$ נותנת $142\ \text{ps}$ – גם קרוב, בטעות של פחות מ-10% כמו שהמרצה אמר).
**למה לא האחרות:** א – חצי מהערך (זה $\frac{t_{PHL}}2$). ג – שכחו את $(W/L)_n=2$. ד – טעות של פי 10 ביחידות.""",
    r"""1. $V_t=0.2V_{DD}$ ← הקירוב תקף.
2. $t_{PHL}=\frac{1.6\cdot50f}{120\mu\cdot2\cdot2.5}=133$ ps (מדויק: $134$ ps) ← **ב**.""")

# 10 --------------------------------------------------------------- inverter chain (L7)
add(10, "שרשרת מהפכים", "הדוגמה מהלוח בהרצאה 7 (F=64: N=1,2,3,4) ודוגמת F=8",
    r"""A minimum inverter with input capacitance $C_{g,1}$ must drive $C_L=125\,C_{g,1}$. Each stage has delay $t_{p0}\left(1+\frac{f}{\gamma}\right)$ with $\gamma=1$, where $f$ is the stage fan-out.
Which number of stages $N$ gives the minimum total delay, and what is that delay?""",
    [r"$N=3$, $t_p=18.0\,t_{p0}$", r"$N=2$, $t_p=24.4\,t_{p0}$", r"$N=4$, $t_p=17.4\,t_{p0}$",
     r"$N=1$, $t_p=126\,t_{p0}$"],
    "ג",
    [r"$F=\frac{C_L}{C_{g,1}}=125$, וכל דרגה מקבלת $f=\sqrt[N]{F}$.",
     r"$N_{opt}=\frac{\ln F}{1.28}$ – ואז בודקים את השלמים משני הצדדים."],
    r"""**נוסחאות (הרצאה 7):**
$$F=\frac{C_L}{C_{g,1}},\qquad f=\sqrt[N]{F},\qquad t_p=N\,t_{p0}\left(1+\frac{f}{\gamma}\right)$$
**$N$ אופטימלי:**
$$N=\frac{\ln F}{1.28}=\frac{\ln125}{1.28}=\frac{4.83}{1.28}=3.77\ \Rightarrow\ 3\ \text{or}\ 4$$
**השוואה (כמו הטבלה בלוח):**

| $N$ | $f=\sqrt[N]{125}$ | $t_p/t_{p0}$ |
|---|---|---|
| 1 | 125 | $1+125=126$ |
| 2 | 11.18 | $2(12.18)=24.4$ |
| 3 | 5 | $3(6)=18.0$ |
| 4 | 3.34 | $4(4.34)=17.4$ |
| 5 | 2.63 | $5(3.63)=18.1$ |

**המינימום:** $N=4$ עם $17.4\,t_{p0}$. גדלי המהפכים: $1,\ f,\ f^2,\ f^3=1,\ 3.34,\ 11.2,\ 37.4$ (ביחידות המהפך המינימלי).
💡 כמו בהרצאה: העקומה שטוחה ליד המינימום (18.0 מול 17.4), אבל מהפך בודד נותן פי 7 יותר השהייה.
**למה לא האחרות:** א – עיגול של $3.77$ כלפי מטה בלי לבדוק את $N=4$. ב, ד – פחות דרגות, השהייה גדולה בהרבה.""",
    r"""1. $F=125$, $N_{opt}=\frac{\ln125}{1.28}=3.77$.
2. $N=3$: $3(1+5)=18$; $N=4$: $4(1+3.34)=17.4$.
3. מינימום ב-$N=4$, $17.4\,t_{p0}$ ← **ג**.""")

# 11 --------------------------------------------------------------- complex gate sizing (L8, P5 ex. 5, P7)
add(11, "מידוד שער CMOS מורכב", "התרגיל הפתור בהרצאה 8 (מידוד שער מורכב) ותרגיל 5 בתרגול 5",
    r"""Static CMOS gate: $Y=\overline{(A+B)\,C+D}$. The reference inverter has $W_n=1\ \mu\text{m}$ and $W_p=2\ \mu\text{m}$. Size the pull-up network so that its worst case equals the reference inverter.
What are the PMOS widths $(W_{pA},\,W_{pB},\,W_{pC},\,W_{pD})$ in $\mu\text{m}$?""",
    [r"$(4,\ 4,\ 4,\ 2)$", r"$(6,\ 6,\ 6,\ 6)$", r"$(2,\ 2,\ 4,\ 4)$", r"$(6,\ 6,\ 3,\ 6)$"],
    "ד",
    [r"קודם בונים את ה-PDN (פלוס = מקביל, כפל = טור), ואז ה-PUN הדואלי (טור ↔ מקביל).",
     r"ב-PUN: $D$ בטור עם [$C$ במקביל ל-($A$ בטור עם $B$)]. המסלול הארוך: $D$–$A$–$B$.",
     r"בכל מסלול סכום ההפכיים צריך להיות $\frac1{W_p}=\frac12$."],
    r"""**שלב 1 – PDN** (מוליכה כש-$(A+B)C+D=1$):
- $D$ במקביל לענף [$C$ בטור עם ($A$ במקביל ל-$B$)].

**שלב 2 – PUN הדואלי** (טור ↔ מקביל):
- $D$ בטור עם [$C$ במקביל ל-($A$ בטור עם $B$)].
- בדיקה: ה-PUN מוליכה כש-$\bar D\,(\bar C+\bar A\bar B)=1$ = המשלים של $D+C(A+B)$ ✔

**שלב 3 – מידוד PUN** (המקרה הגרוע = המסלול הארוך):
- מסלול $D$–$A$–$B$: 3 בטור ← כל אחד $3W_p=6\ \mu\text{m}$.
- מסלול $D$–$C$: $D$ כבר $6$, לכן
$$\frac16+\frac1{W_{pC}}=\frac12\ \Rightarrow\ \frac1{W_{pC}}=\frac13\ \Rightarrow\ W_{pC}=3\ \mu\text{m}$$

**תוצאה:** $(W_{pA},W_{pB},W_{pC},W_{pD})=(6,\ 6,\ 3,\ 6)\ \mu\text{m}$.
(לשם השלמה, ה-PDN: $D=1$, ו-$C$ בטור עם $A$ (או $B$) ← $C=A=B=2\ \mu\text{m}$.)
**בדיקה למסלול הארוך:** $\frac16+\frac16+\frac16=\frac12=\frac1{W_p}$ ✔
💡 כמו $Q_{PB}=1.875$ בהרצאה 8: טרנזיסטור שחולק מסלול עם טרנזיסטור שכבר הוגדל מקבל רוחב קטן יותר (כאן $C$ מקבל $3$ ולא $6$).
**למה לא האחרות:** א – כל טרנזיסטור לפי מספר הכניסות, בלי מסלולים. ב – הגדילו את $C$ פי 3 למרות שבמסלול שלו יש רק 2 טרנזיסטורים. ג – מידדו את ה-PDN במקום את ה-PUN.""",
    r"""1. PDN: $D\parallel[C-(A\parallel B)]$; PUN: $D-[C\parallel(A-B)]$.
2. $D$–$A$–$B$ בטור ← $3\cdot2=6$ μm לכל אחד.
3. $\frac16+\frac1{W_C}=\frac12$ ← $W_C=3$ μm ← **ד**.""")

out = Path(__file__).resolve().parents[1] / "digital_mock1_1312.json"
out.write_text(json.dumps([dict(ord=900 + k, **q) for k, q in enumerate(Q)], ensure_ascii=False, indent=1), encoding="utf-8")
print(out, len(Q))
