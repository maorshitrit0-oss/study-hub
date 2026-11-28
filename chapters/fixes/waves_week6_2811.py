"""Waves week 6 (28/11/2026): exam 20.03.24 Q2 (0e0f992d) rewritten. In the exam figure the stub sits in the lower
conductor and the Hebrew says "גדם טורי" - a SERIES short stub (the official solution adds the stub impedance in
series, and ZL2 in series too). The stored solution used a shunt stub - every number was wrong. Exact values checked
in python; the official chart readings are quoted. Writes chapters/fix_2811_waves_w6.json."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SP = Path("/tmp/claude-0/-home-user-study-hub/07493fa9-fb63-5beb-830d-81523c08fa4e/scratchpad")
OK = "\n\n> 🔎 נבדק מחדש (28/11): נפתר מחדש מול טופס המבחן והפתרון הרשמי (20.03.24); המספרים המדויקים חושבו מחדש."

Q = r"""**שאלה 2** (מבחן 20.03.24, 40 נק'). קווי התמסורת חסרי הפסדים, $Z_0=75\ \Omega$, $v_p=2\cdot10^8\ \frac{\text{m}}{\text{s}}$. עומס שעכבתו בתדר $60\text{ GHz}$ היא $Z_{L1}=(50+j25)\ \Omega$ מתואם לקו הראשי באמצעות **גדם טורי מקוצר**. מקור $V_g=2\text{ V}$ מתואם לקו ($Z_g=Z_0$).

**המעגל (לפי האיור):** המקור ⇐ קו ראשי ⇐ הדקים $a$-$a'$. מ-$a$-$a'$ קו באורך $d$ עד $Z_{L1}$. הגדם (קו מקוצר באורך $l$) מחובר **בטור** במוליך התחתון, ב-$a'$. במוליך העליון מתג: במצב $a$ – חיבור ישיר; במצב $b$ – $Z_{L2}$ נכנס בטור בין $b$ ל-$a$.

א. (10 נק') המתג ב-$a$, $f_0=60\text{ GHz}$: מצא (סמית ו/או חישוב) את $d$ ואת $l$ כך ש-$\text{VSWR}=1$ בקו הראשי. מהי $Z_{in}$ (הדקים $a$-$a'$)? אם קשה לתאם בגדמים – הצע שיטה עם רכיבים מרוכזים וחשב אותם.
ב. (10 נק') תדר העבודה יורד ל-$f_1=45\text{ GHz}$ (העומס לא תלוי בתדר). מצא את $Z_{in}$. אם בחרת שיטה אחרת בסעיף א – איך שינוי התדר ישפיע עליה?
ג. (10 נק') ב-$f_1$: מצא את $\Gamma_{in}$ ואת ה-VSWR בקו הראשי.
ד. (10 נק') המתג ל-$b$: נוסף $Z_{L2}=(75-j40)\ \Omega$. ב-$f_1$, מצא את ההספק הממוצע לשני הצרכנים יחד (אין תיאום לקו הראשי)."""

S = r"""### 📘 מה צריך לדעת קודם
- גדם **טורי** ⇐ עובדים ב**עכבות**: $z_{in}=z(d)+z_{stub}$. מחפשים $d$ שבו $z(d)=1+jx$, והגדם מבטל את $jx$.
- גדם מקוצר: $z_{stub}=j\tan(\beta l)$. עכבה לאורך קו: $Z(d)=Z_0\frac{Z_L+jZ_0\tan\beta d}{Z_0+jZ_L\tan\beta d}$.
- שינוי תדר: $\beta d$ ו-$\beta l$ משתנים ביחס $\frac{f_1}{f_0}$; האורכים הפיזיים קבועים.

### ✍️ הדרך המלאה (כמו במחברת)
**א.** $\lambda_0=\frac{2\cdot10^8}{60\cdot10^9}=\frac{1}{300}\text{ m}=3.33\text{ mm}$, $z_L=\frac{50+j25}{75}=0.667+j0.333$ (בסמית: $0.077\lambda$ לכיוון המקור).

נע לכיוון המקור עד מעגל $r=1$: $z(d)=1+j0.577$ (אנליטית: $\tan\beta d=0.464$):
✅ $d=\frac{\arctan0.464}{2\pi}\lambda_0=0.0692\lambda_0=0.231\text{ mm}$

הגדם צריך $z_{stub}=-j0.577$: $\tan\beta l=-0.577$ ⇐ $\beta l=150^\circ$:
✅ $l=\frac{5}{12}\lambda_0=0.417\lambda_0=1.39\text{ mm}$

✅ $Z_{in}=75\ \Omega$ (מתואם).

(בפתרון הרשמי, מהסמית: $d=0.072\lambda=0.24\text{ mm}$, $l=0.414\lambda=1.38\text{ mm}$ – אותו פתרון בדיוק קריאה. פתרון שני: $z(d)=1-j0.577$ ב-$d=0.274\lambda_0=0.915\text{ mm}$ עם גדם $l=\frac{\lambda_0}{12}=0.278\text{ mm}$.)

**שיטה עם רכיב מרוכז:** במקום הגדם – **קבל בטור** עם $X_C=-0.577\cdot75=-43.3\ \Omega$:
$$C=\frac{1}{2\pi\cdot60\cdot10^9\cdot43.3}\approx61\text{ fF}$$

**ב.** $f_1=45\text{ GHz}$ ⇐ $\lambda_1=4.44\text{ mm}$; האורכים החשמליים: $d=0.0519\lambda_1$, $l=0.3125\lambda_1$.
- הקו: $z(d)=0.886+j0.531$
- הגדם: $z_{stub}=j\tan(0.75\cdot150^\circ)=j\tan112.5^\circ=-j2.414$
$$z_{in}=0.886+j0.531-j2.414=0.886-j1.883$$
✅ $Z_{in}=75\,z_{in}\approx(66.5-j141)\ \Omega$

(רשמי, בקריאה מהסמית: $66-j153.75\ \Omega$.)

**לגבי הקבל:** $X_C\propto\frac1f$ ⇐ ב-$45\text{ GHz}$: $-57.7\ \Omega$ במקום $-43.3$. הקבל "זז" לאט יותר מהגדם ($-2.414\cdot75=-181\ \Omega$!), ולכן התיאום עם קבל פחות רגיש לתדר.

**ג.**
$$\Gamma_{in}=\frac{Z_{in}-75}{Z_{in}+75}=\frac{-8.5-j141}{141.5-j141}$$
✅ $\Gamma_{in}\approx0.71\angle-48.5^\circ$, $\text{VSWR}=\frac{1+0.71}{1-0.71}\approx5.8$

(רשמי: $0.73\angle-46^\circ$, $\text{SWR}=6.4$ – ההבדל מקריאת הסמית.)

**ד.** $Z_{L2}$ בטור: $Z_{tot}=Z_{in}+Z_{L2}=(66.5-j141)+(75-j40)=141.5-j181\ \Omega$.
$$\Gamma_L=\frac{141.5-j181-75}{141.5-j181+75}\ \Rightarrow\ |\Gamma_L|=0.684$$
המקור מתואם לקו ⇐ הגל הנכנס: $|V_0^+|=V_g\frac{Z_0}{Z_0+Z_g}=1\text{ V}$:
$$P_L=\frac12\frac{|V_0^+|^2}{Z_0}\left(1-|\Gamma_L|^2\right)=\frac{1}{150}\left(1-0.468\right)$$
✅ $P_L\approx3.5\text{ mW}$ (רשמי: $|\Gamma|=0.705$, $3.35\text{ mW}$)

> ⚠️ בפתרון הקודם הגדם טופל כגדם **מקבילי** (באדמיטנסים) – לפי האיור והנוסח העברי ("גדם טורי") הוא **טורי**, ולכן כל המספרים שם ($d=1.20\text{ mm}$, $\text{VSWR}=3.08$, $6.10\text{ mW}$) לא נכונים.

💡 **הרעיון:** טורי ⇐ עכבות ומעגל $r=1$; מקבילי ⇐ אדמיטנסים ומעגל $g=1$. תיאום בגדם עובד רק בתדר אחד – בשינוי תדר הוא נשבר."""


def main():
    xs = {x["id"][:8]: x for x in json.loads((SP / "w_all.json").read_text(encoding="utf-8"))}
    x = xs["0e0f992d"]
    out = [{"id": x["id"], "title": "שאלה 2 - תיאום עכבות בגדם טורי ושינוי תדר", "question_md": Q, "solution_md": S + OK,
            "uncertain": False}]
    (HERE.parent / "fix_2811_waves_w6.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    print(len(out), "exercises")


if __name__ == "__main__":
    main()
