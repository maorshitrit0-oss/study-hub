"""🎯 Predicted exam questions - waves, transmission lines (28/11/2026; lectures 5-6 + practices 5-6 taught since the
first three). Built like question 2 of 20.03.24 (stub + frequency change) and question 1 of 25.07.24 (bounce diagram),
new data. Every number asserted. python predict_waves_tl.py -> chapters/predict-waves-tl.json (inspect=exercises)."""
import cmath
import json
import math
from pathlib import Path

Q = []


def q(title, question, solution):
    Q.append({"add": True, "free": True, "source": "exam", "title": "🎯 שאלה צפויה: " + title, "question_md": question,
              "solution_md": solution, "exam_style": True, "uncertain": False})


Z0, ZL = 50, 25 - 25j


def zin(zl, bl):
    t = math.tan(bl)
    return Z0 * (zl + 1j * Z0 * t) / (Z0 + 1j * zl * t)


GL = (ZL - Z0) / (ZL + Z0)
assert abs(abs(GL) - 0.447) < 1e-3 and abs(math.degrees(cmath.phase(GL)) + 116.6) < 0.1
dA, lA, dB, lB = 0.25, 0.375, 0.4262, 0.125
assert abs(zin(ZL, 2 * math.pi * dA) / Z0 - (1 + 1j)) < 1e-9
assert abs(zin(ZL, 2 * math.pi * dB) / Z0 - (1 - 1j)) < 1e-3


def vswr(d, l, k):
    z = zin(ZL, 2 * math.pi * d * k) / Z0 + 1j * math.tan(2 * math.pi * l * k)
    g = abs((z - 1) / (z + 1))
    return (1 + g) / (1 - g)


assert abs(vswr(dA, lA, 0.8) - 12.1) < 0.1 and abs(vswr(dB, lB, 0.8) - 2.78) < 0.02
q("תיאום בגדם טורי ושינוי תדר – איזה פתרון עדיף",
  r"""(כמו שאלה 2 במבחן 20.03.24, נתונים אחרים.) קו חסר הפסדים, $Z_0=50\ \Omega$, תדר $f_0=2\text{ GHz}$. העומס $Z_L=(25-j25)\ \Omega$. מתאמים אותו ל-$\text{VSWR}=1$ ב**גדם טורי מקוצר** במרחק $d$ מהעומס.

1. חשב את $\Gamma_L$ ואת ה-VSWR בלי תיאום.
2. מצא את **שני** הפתרונות ($d$, $l$) – באורכי גל.
3. **הקאץ':** התדר יורד ל-$1.6\text{ GHz}$ (העומס לא משתנה). חשב את ה-VSWR בכל אחד מהפתרונות. איזה עדיף?""",
  r"""### 📘 מה צריך לדעת קודם
- גדם **טורי** ⇐ עכבות: מחפשים $z(d)=1\pm jx$, והגדם המקוצר $z_s=j\tan\beta l$ מבטל את $jx$.
- $\lambda/4$ הופך עכבה: $z(\lambda/4)=\frac{1}{z_L}$.

### ✍️ הדרך המלאה (כמו במחברת)
**1.** $z_L=\frac{25-j25}{50}=0.5-j0.5$:
$$\Gamma_L=\frac{z_L-1}{z_L+1}=\frac{-0.5-j0.5}{1.5-j0.5}$$
✅ $\Gamma_L\approx0.447\angle-116.6^\circ$, $\text{VSWR}=\frac{1.447}{0.553}\approx2.62$

**2.**
- **פתרון א:** $d=\frac{\lambda}{4}$ ⇐ $z=\frac{1}{0.5-j0.5}=1+j1$ – כבר על מעגל $r=1$! הגדם צריך $z_s=-j1$: $\tan\beta l=-1$ ⇐ $\beta l=135^\circ$.
✅ $d=0.25\lambda$, $l=0.375\lambda$
- **פתרון ב:** $z(d)=1-j1$ ב-$d=0.426\lambda$; הגדם $z_s=+j1$ ⇐ $\beta l=45^\circ$.
✅ $d=0.426\lambda$, $l=0.125\lambda$

**3.** ב-$1.6\text{ GHz}$ כל האורכים החשמליים כפול $0.8$:
- פתרון א: $z=z(0.2\lambda)+j\tan(108^\circ)=0.594-j2.42$ ⇐ ✅ $\text{VSWR}\approx12.1$
- פתרון ב: $z=z(0.341\lambda)+j\tan(36^\circ)=2.61+j0.62$ ⇐ ✅ $\text{VSWR}\approx2.8$

✅ **פתרון ב עדיף** – הגדם שלו קצר ($\lambda/8$), ו-$\tan\beta l$ ליד $45^\circ$ משתנה לאט; הגדם של פתרון א ($135^\circ$) כמעט ב"קוטב" של הטנגנס ומשתנה מהר. (בלי תיאום בכלל: $2.62$ – פתרון א גרוע מזה!)

💡 **הרעיון:** תיאום בגדם עובד בתדר אחד. כשיש שני פתרונות – הקצר יותר (בעיקר הגדם) פחות רגיש לתדר. זה בדיוק הסעיף "התדר ירד" במבחנים."""
)

V, Rg, RL = 10, 25, 100
V1 = V * Z0 / (Rg + Z0)
gL, gg = (RL - Z0) / (RL + Z0), (Rg - Z0) / (Rg + Z0)
vL = [V1 * (1 + gL) * sum((gL * gg) ** i for i in range(n + 1)) for n in range(3)]
assert abs(V1 - 6.667) < 1e-3 and abs(vL[0] - 8.889) < 1e-3 and abs(vL[1] - 7.901) < 1e-3 and abs(vL[2] - 8.011) < 1e-3
vs2 = V1 + V1 * gL * (1 + gg)
assert abs(vs2 - 8.148) < 1e-3
q("דיאגרמת הדים – מקור מדרגה, עומס לא מתואם",
  r"""(כמו שאלה 1 במבחן 25.07.24, נתונים אחרים.) מקור מדרגה $V_g=10\text{ V}$ עם $R_g=25\ \Omega$ נסגר ב-$t=0$ על קו חסר הפסדים, $Z_0=50\ \Omega$, זמן מעבר $T$. בקצה – $R_L=100\ \Omega$.

1. מה המתח שנכנס לקו ב-$t=0^+$? מה מקדמי ההחזרה בעומס ובמקור?
2. שרטט דיאגרמת הדים, ומצא את המתח על העומס עד $t=6T$ ואת המתח בכניסת הקו עד $t=3T$.
3. **הקאץ':** מה המתח על העומס במצב מתמיד? (בלי לסכם טור)""",
  r"""### 📘 מה צריך לדעת קודם
- ברגע הראשון המקור רואה רק את $Z_0$: $V_1^+=V_g\frac{Z_0}{R_g+Z_0}$.
- $\Gamma_L=\frac{R_L-Z_0}{R_L+Z_0}$, $\Gamma_g=\frac{R_g-Z_0}{R_g+Z_0}$; כל גל שמגיע לקצה מתווסף עם $(1+\Gamma)$.

### ✍️ הדרך המלאה (כמו במחברת)
**1.** ✅ $V_1^+=10\cdot\frac{50}{75}=6.67\text{ V}$, $\Gamma_L=\frac{50}{150}=\frac13$, $\Gamma_g=\frac{-25}{75}=-\frac13$

**2.** הגלים: $6.67$ ⇐ (בעומס) $+2.22$ ⇐ (במקור) $-0.741$ ⇐ (בעומס) $-0.247$ ⇐ $+0.082$ ...
- על העומס: $0<t<T$: $0$; $T<t<3T$: $6.67\cdot\frac43=8.89\text{ V}$; $3T<t<5T$: $8.89-0.741\cdot\frac43=7.90\text{ V}$; $5T<t<7T$: $8.01\text{ V}$.
✅ $V_L$: $0\to8.89\to7.90\to8.01\text{ V}$
- בכניסה: $0<t<2T$: $6.67\text{ V}$; $2T<t<4T$: $6.67+2.22\cdot\left(1-\frac13\right)=8.15\text{ V}$.
✅ $V_{in}$: $6.67\to8.15\text{ V}$

**3.** במצב מתמיד (DC) הקו הוא סתם חוט – מחלק מתח:
✅ $V_L(\infty)=10\cdot\frac{100}{125}=8\text{ V}$ (והתנודות סביבו דועכות פי $\Gamma_L\Gamma_g=-\frac19$ בכל הלוך-חזור)

💡 **הרעיון:** הדיאגרמה מתארת את המעבר; התשובה הסופית תמיד מחלק המתח של DC – זו בדיקה מהירה לכל החישוב."""
)

if __name__ == "__main__":
    (Path(__file__).resolve().parent.parent / "predict-waves-tl.json").write_text(json.dumps(Q, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(Q), "predicted")
