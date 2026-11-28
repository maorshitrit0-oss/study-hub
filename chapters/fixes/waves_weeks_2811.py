"""Waves week-list exercises verified by hand (28/11/2026 night). Numbers re-computed in python (exact lossy-medium
gamma, line formulas, Smith-chart answers). Fixed: b56401e0 (projection used another example's C: A.C = -16, not 11),
76e1fee9 (hollow: solved from the sheet's figure; matches the sheet's final answers 2.2 and 2.3), 19307f4d exact
values noted. Others correct."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SP = Path("/tmp/claude-0/-home-user-study-hub/07493fa9-fb63-5beb-830d-81523c08fa4e/scratchpad")
OK = "\n\n> 🔎 נבדק מחדש (28/11): כל שלב והתוצאה נבדקו ונמצאו נכונים."
DONE = "\n\n> 🔎 נבדק מחדש (28/11): נפתר מחדש; המספרים חושבו מחדש."

SB5 = r"""### 📘 מה צריך לדעת קודם
- מכפלה סקלרית: $\vec A\cdot\vec B=A_xB_x+A_yB_y+A_zB_z=|\vec A||\vec B|\cos\varphi$.
- היטל וקטורי של $\vec A$ על $\vec C$: $\frac{\vec A\cdot\vec C}{|\vec C|^2}\vec C$.

### ✍️ הדרך המלאה (כמו במחברת)
**1. הזווית:**
$$\vec A\cdot\vec B=0-8-3=-11,\quad|\vec A|=\sqrt{14}=3.742,\quad|\vec B|=\sqrt{17}=4.123$$
$$\cos\varphi=\frac{-11}{15.43}=-0.713$$
✅ $\varphi\approx135.5^\circ$

**2. ההיטל:**
$$\vec A\cdot\vec C=1\cdot2+2\cdot(-3)+(-3)\cdot4=2-6-12=-16,\qquad|\vec C|^2=4+9+16=29$$
✅ $\text{proj}_{\vec C}\vec A=-\frac{16}{29}\vec C\approx(-1.10,\ 1.66,\ -2.21)$ (ההיטל הסקלרי: $-\frac{16}{\sqrt{29}}=-2.97$ – הזווית בין $\vec A$ ל-$\vec C$ קהה)

> ⚠️ בפתרון הקודם נכתב $\frac{11}{29}\vec C$ – זה מדוגמה 3.1, שבה $\vec C=(5,0,-2)$. כאן $\vec C=(2,-3,4)$.

💡 **הרעיון:** היטל = "כמה מ-$\vec A$ הולך בכיוון $\vec C$"; סימן שלילי = בכיוון ההפוך."""

S76 = r"""### 📘 מה צריך לדעת קודם
- **לפי האיור:** בתחילת הקו ($z=0$) מתג. במצב $A$ הקו מחובר למקור $V_s=1\text{ V}$ דרך $R_s=3Z_0$; במצב $B$ – לנגד $R=6Z_0$ לאדמה (בלי מקור). בקצה ($z=L$) $R_L=3Z_0$.
- הגל הראשון: $V_1^+=V_s\frac{Z_0}{R_s+Z_0}$; מקדמי החזרה $\rho=\frac{R-Z_0}{R+Z_0}$.

### ✍️ הדרך המלאה (כמו במחברת)
**2.1** במצב $B$ זמן רב – אין מקור, הקו ריק. ב-$t=0$ עוברים ל-$A$:
$$V_1^+=1\cdot\frac{Z_0}{4Z_0}=0.25\text{ V},\qquad\rho_L=\frac{3-1}{3+1}=0.5,\qquad\rho_S=\frac{3-1}{3+1}=0.5$$
דיאגרמת ההדים: $+0.25$ (יוצא ב-0) ⇐ $+0.125$ (חוזר מהעומס ב-$T$) ⇐ $+0.0625$ (מהמקור ב-$2T$) ⇐ $+0.03125$ ($3T$) ⇐ $+0.0156$ ($4T$) ⇐ $+0.0078$ ($5T$) ⇐ $+0.0039$ ($6T$) – כל גל חצי מהקודם.

**2.2** על העומס מגיע גל בכל $T,3T,5T,\dots$, כל פעם עם $(1+\rho_L)$:
$$V_{R_L}=\sum_{n=0}^{\infty}(1+\rho_L)V_1^+(\rho_L\rho_S)^n=0.375\sum_{n=0}^{\infty}\left(\tfrac14\right)^n$$
✅ $V_{R_L}=\sum_{n=1}^{\infty}\frac{3}{2^{2n+1}}$ (כמו בתשובות הסופיות): $0.375\to0.469\to0.492\to\dots\to0.5\text{ V}$
בדיקה: במצב מתמיד מחלק מתח – $1\cdot\frac{3Z_0}{3Z_0+3Z_0}=0.5\text{ V}$ ✓.

**2.3** באמצע הקו גל מגיע כל $T$, החל מ-$\frac T2$: הסכומים $0.25,\ 0.375,\ 0.4375,\ 0.469,\ 0.484,\ 0.492$ ב-$t=0.5T,1.5T,\dots,5.5T$.
✅ הסף $0.49\text{ V}$ נחצה לראשונה ב-$t=5.5T$ (מ-$0.484$ ל-$0.492$). המתג חוזר ל-$B$: בתחילת הקו $R=6Z_0$ בלי מקור.
✅ $\rho_L=0.5$, $\rho_S=\frac{6-1}{6+1}=\frac57$ (כמו בתשובות הסופיות)

💡 **הרעיון:** כל מעבר של המתג משנה את תנאי השפה בתחילת הקו – מקדם ההחזרה שם, ואם יש מקור."""


def main():
    xs = {x["id"][:8]: x for x in json.loads((SP / "wl_waves.json").read_text(encoding="utf-8"))}
    out = []
    for k, x in xs.items():
        fx = {"id": x["id"], "title": x["title"], "uncertain": False}
        if k == "b56401e0":
            fx["solution_md"] = SB5 + DONE
        elif k == "76e1fee9":
            fx["solution_md"] = S76 + DONE
        elif k == "19307f4d":
            fx["solution_md"] = x["solution_md"].rstrip() + "\n\n> בדיקה בחישוב מדויק של $\\gamma=\\sqrt{j\\omega\\mu(\\sigma+j\\omega\\varepsilon)}$: $\\alpha=83.4\\ \\frac{1}{\\text{m}}$, $\\beta=946.8\\ \\frac{\\text{rad}}{\\text{m}}$, $\\delta=12.0\\text{ mm}$ – ההבדל מהקירוב פחות מ-0.5%." + OK
        elif k == "c43eaff2":
            fx["solution_md"] = x["solution_md"].replace("y = 0.61 + j0.66", "y = 0.60 + j0.66").rstrip() + OK
        else:
            fx["solution_md"] = x["solution_md"].rstrip() + OK
        out.append(fx)
    (HERE.parent / "fix_2811_waves_weeks.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    print(len(out))


if __name__ == "__main__":
    main()


S587 = r"""### 📘 מה צריך לדעת קודם
- $V_1^+=V_s\frac{Z_0}{R_s+Z_0}$; $\rho_L=\frac{R_L-Z_0}{R_L+Z_0}$, $\rho_S=\frac{R_s-Z_0}{R_s+Z_0}$; כל גל שמגיע לעומס מוסיף $(1+\rho_L)$ מעצמו.
- פולס קצר מ-$2T$ לא "נפגש" עם ההחזרות שלו – כל הד הוא עותק מוקטן של הפולס.

### ✍️ הדרך המלאה (כמו במחברת)
**1.1** $V_1^+=1\cdot\frac{60}{40+60}=0.6\text{ V}$ (פולס ברוחב $1\text{ ns}$), $\rho_L=\frac{60}{180}=\frac13$, $\rho_S=\frac{-20}{100}=-0.2$, $\rho_L\rho_S=-\frac1{15}$.
- על העומס: ב-$1$–$2\text{ ns}$: $0.6\cdot\frac43=0.8\text{ V}$; ב-$3$–$4\text{ ns}$: $0.8\cdot\left(-\frac1{15}\right)=-0.053\text{ V}$; ב-$5$–$6\text{ ns}$: $+0.0036\text{ V}$ ...
✅ $V_L$ בחלון ה-$n$: $0.8\left(-\frac1{15}\right)^n\text{ V}$ ב-$(2n+1)$–$(2n+2)\text{ ns}$; $I_L=\frac{V_L}{120}$: $6.67\text{ mA}$, $-0.44\text{ mA}$, ...
- **בעירור DC** (מדרגה במקום פולס) הסכום: $V_L=\sum_{n=0}^{\infty}(\rho_L\rho_S)^n(1+\rho_L)V_1^+=\frac{0.8}{1+\frac1{15}}=0.75\text{ V}$ = בדיוק מחלק המתח $\frac{120}{40+120}$ – ✅ כאילו הקו "קצר" (חוט בלי השפעה) – כך הקו מתנהג ב-DC.

**1.2** כניסה משולשת ($100\text{ V}$ שיא ב-$0.1\text{ ns}$, אפס ב-$0.3\text{ ns}$) – קצרה מ-$2T$:
✅ על העומס: עותק של המשולש באיחור $1\text{ ns}$ בשיא $100\cdot0.6\cdot\frac43=80\text{ V}$ (זרם $0.67\text{ A}$); אחריו ב-$3\text{ ns}$ עותק הפוך בשיא $-5.33\text{ V}$, ב-$5\text{ ns}$ $+0.36\text{ V}$ ...

💡 **הרעיון:** בדיאגרמת הדים כל מעבר לקצה מכפיל ב-$\rho$; עם פולס קצר רואים כל הד בנפרד, ועם DC הסכום חוזר למחלק המתח."""


def add587():
    path = HERE.parent / "fix_2811_waves_weeks.json"
    out = json.loads(path.read_text(encoding="utf-8"))
    for fx in out:
        if fx["id"].startswith("587d0b1c"):
            fx["solution_md"] = S587 + DONE
    path.write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")


if __name__ == "__main__":
    add587()
