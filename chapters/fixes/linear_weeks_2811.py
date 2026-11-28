"""Linear week-list exercises verified by hand (28/11/2026 night). 23 correct; e869be65 (exam oscillator, was hollow)
solved from the exam figure; fc2c04b3 (hw4 Q9, wrong numbers) re-solved from its load line = sheet's key (VEE 5 V,
RC 2k); 6391f2cc states its approximation (exact Thevenin gives 8.6 V); 30b7e515 broken formula markup rewritten."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SP = Path("/tmp/claude-0/-home-user-study-hub/07493fa9-fb63-5beb-830d-81523c08fa4e/scratchpad")
OK = "\n\n> 🔎 נבדק מחדש (28/11): כל שלב והתוצאה נבדקו ונמצאו נכונים."
DONE = "\n\n> 🔎 נבדק מחדש (28/11): נפתר מחדש מהמקור; המספרים חושבו מחדש."

QE = r"""**שאלה 4** (מבחן, 25 נק'). מתנד: $R_1=R_2=1\text{ k}\Omega$, $R_3$ נתון (בטופס).

**המעגל (לפי האיור):** מגבר שרת. משוב שלילי: $R_3$ מהמוצא לכניסה $-$, ובמקביל לו שתי דיודות הפוכות ($D_1,D_2$); $R_4$ (משתנה) מהכניסה $-$ לאדמה. משוב חיובי: מהמוצא $R_1$ לצומת $X$, ומ-$X$ עוד $R_1$ לאדמה; מ-$X$ גם $R_2$ בטור עם $L\parallel C$ לאדמה. הכניסה $+$ מחוברת ל-$X$.

1. כתוב ביטוי ל-$\beta\equiv\frac{V_+}{V_o}$.
2. תכנן $L$ ו-$C$ לתדר תנודות $10\text{ kHz}$. הסבר.
3. מהו $R_4$ שבו מתקבלות תנודות?
4. מגדילים את $R_2$ מ-$1\text{ k}\Omega$ ל-$2\text{ k}\Omega$. מה משתנה (תדר, משרעת)?"""
SE = r"""### 📘 מה צריך לדעת קודם
- תנאי ברקהאוזן: $A\beta=1$ (פאזה $0$). ההגבר של הענף השלילי: $A=1+\frac{R_3}{R_4}$ (לא-הופך).
- $L\parallel C$: $Z_{LC}=\frac{j\omega L}{1-\omega^2LC}$ – ב-$\omega_0=\frac{1}{\sqrt{LC}}$ אינסופית.

### ✍️ הדרך המלאה (כמו במחברת)
**1.** KCL בצומת $X$ ($V_+=X$):
$$\frac{V_o-X}{R_1}=\frac{X}{R_1}+\frac{X}{R_2+Z_{LC}}\ \Rightarrow\ \beta=\frac{V_+}{V_o}=\frac{R_2+Z_{LC}}{2(R_2+Z_{LC})+R_1}$$
✅ ב-$\omega_0$: $Z_{LC}\to\infty$ ⇐ $\beta=\frac12$, ממשי ומקסימלי. בכל תדר אחר $Z_{LC}$ סופי ומדומה ⇐ $|\beta|<\frac12$ ופאזה $\ne0$.

**2.** $f_0=\frac{1}{2\pi\sqrt{LC}}=10\text{ kHz}$. למשל $C=100\text{ nF}$:
$$L=\frac{1}{(2\pi\cdot10^4)^2\cdot10^{-7}}=2.53\text{ mH}$$
✅ $C=100\text{ nF}$, $L\approx2.5\text{ mH}$ (ערכים מעשיים; כל זוג עם $LC=2.53\cdot10^{-10}\ \text{s}^2$).

**3.** $A\beta\ge1$ ⇐ $\left(1+\frac{R_3}{R_4}\right)\cdot\frac12\ge1$ ⇐ $\frac{R_3}{R_4}\ge1$:
✅ $R_4\le R_3$ – הגבול $R_4=R_3$ ($A=2$); להתנעה בוחרים $R_4$ מעט קטן מ-$R_3$, והדיודות מגבילות את המשרעת.

**4.** ✅ **התדר לא משתנה** (תלוי רק ב-$LC$), ו**המשרעת לא משתנה** (ב-$f_0$ עדיין $\beta=\frac12$; המשרעת נקבעת בדיודות ו-$R_3,R_4$). מה שמשתנה: $\beta$ פחות סלקטיבי בתדר (עם $R_2$ גדול $\beta$ מתחיל קרוב יותר ל-$\frac12$ גם רחוק מ-$f_0$) ⇐ **ניקיון ספקטרלי** פחות טוב.

💡 **הרעיון:** רשת המשוב החיובי בוחרת את התדר (המקסימום של $\beta$), והמשוב השלילי קובע את ההגבר הדרוש – $1/\beta$."""

SF = r"""### 📘 מה צריך לדעת קודם
- קו עומס: $V_{CE}=(V_{CC}-V_{EE})-I_CR_C$ – החיתוך עם ציר $V_{CE}$ ($I_C=0$) ועם ציר $I_C$ ($V_{CE}=0$).
- לפי האיור: $V_{CC}$ דרך $R_C$ לקולקטור, ובאמיטר מקור $V_{EE}$ לאדמה; בבסיס $V_{BB}$ דרך $R_B$.

### ✍️ הדרך המלאה (כמו במחברת)
1. מהגרף: החיתוך $V_{CE}=15\text{ V}$ ⇐ $V_{CC}-V_{EE}=15$ ⇐ ✅ $V_{EE}=5\text{ V}$.
2. החיתוך $I_C=7.5\text{ mA}$ ⇐ $R_C=\frac{15}{7.5\text{ mA}}$ ⇐ ✅ $R_C=2\text{ k}\Omega$.
3. בדיקה בנקודת העבודה: $15-1.86\cdot2=11.28\text{ V}$ ✓.
4. $I_B=\frac{1.86}{50}=37.2\ \mu\text{A}$; בחוג הבסיס: $V_{BB}=I_BR_B+0.7+5$ ⇐ ✅ $V_{BB}=5.7+37.2\ \mu\text{A}\cdot R_B$ – משוואה אחת לשני נעלמים: בוחרים אחד (למשל $R_B=100\text{ k}\Omega$ ⇐ $V_{BB}=9.42\text{ V}$).

(בתשובות הסופיות של עבודת הבית: $V_{EE}=5\text{ V}$, $R_C=2\text{ k}\Omega$ – זהה.)
> ⚠️ בפתרון הקודם הופיעו מספרים שלא קשורים לשאלה ($10\text{ V}$, $6\text{ V}$, $2\text{ mA}$).

💡 **הרעיון:** קו העומס נותן את $V_{CC}-V_{EE}$ ואת $R_C$; חוג הבסיס נותן רק קשר בין $V_{BB}$ ל-$R_B$."""

S30 = r"""התשובה: **א**

### 📘 מה צריך לדעת קודם
- ה-7805 שומר $5\text{ V}$ בין המוצא שלו להדק ה-GND שלו. עוקב המתח מחבר את הדק ה-GND לזחלן של הפוטנציומטר, בלי לשאוב ממנו זרם.
- לכן על $2\text{ k}\Omega$ + החלק העליון $R_x$ יש תמיד $5\text{ V}$, ואותו זרם עובר בכל הענף ($12\text{ k}\Omega$).

### ✍️ הדרך המלאה (כמו במחברת)
1. $$I=\frac{5}{2\text{k}+R_x}$$
2. $$V_{out}=I\cdot(2\text{k}+10\text{k})=\frac{60\text{ k}}{2\text{ k}+R_x}$$
3. $R_x=10\text{ k}$ ⇐ $V_{out}=\frac{60}{12}=5\text{ V}$ (מינימום); $R_x=0$ ⇐ $V_{out}=\frac{60}{2}=30\text{ V}$ (מקסימום – אם מתח הכניסה מספיק).
4. $R_x=6\text{ k}$ ⇐ $V_{out}=\frac{60}{8}=7.5\text{ V}$.
✅ תחום $5$–$30\text{ V}$, וב-$R_x=6\text{ k}\Omega$: $7.5\text{ V}$.

**למה לא האחרות:** ב – מונה $10\text{ k}$ במקום $60\text{ k}$; ג, ד – תחום והצבה שלא יוצאים מהביטוי.

💡 **הרעיון:** הרגולטור "מחזיק" $5\text{ V}$ על חלק מהענף, והיחס בין כל הענף לחלק הזה מגדיל את המוצא."""


def main():
    xs = {x["id"][:8]: x for x in json.loads((SP / "wl_lin.json").read_text(encoding="utf-8"))}
    out = []
    for k, x in xs.items():
        fx = {"id": x["id"], "title": x["title"], "uncertain": False}
        if k == "e869be65":
            fx.update(question_md=QE, solution_md=SE + DONE)
        elif k == "fc2c04b3":
            fx.update(question_md=x["question_md"].replace("גדול $I_C", "$I_C").replace("מצא את", "קו העומס בגרף: חיתוך $V_{CE}=15\\text{ V}$ וחיתוך $I_C=7.5\\text{ mA}$. מצא את"), solution_md=SF + DONE)
        elif k == "30b7e515":
            fx["solution_md"] = S30 + DONE
        elif k == "6391f2cc":
            fx["question_md"] = x["question_md"].replace("מהו מתח הקולקטור $V_C$?", "בהזנחת זרם הבסיס (מחלק המתח לא מועמס, כמו בהרצאה), מהו מתח הקולקטור $V_C$?")
            fx["solution_md"] = x["solution_md"].rstrip() + "\n\n> הערה: זה בקירוב של ההרצאה (זרם הבסיס לא מעמיס את המחלק). בחישוב המדויק עם תבנין ($R_{TH}=33.3\\text{ k}\\Omega$): $I_B=\\frac{4.3}{33.3+101\\cdot3}=12.8\\ \\mu\\text{A}$ ⇐ $I_C=1.28\\text{ mA}$ ⇐ $V_C\\approx8.6\\text{ V}$. במבחן – לכתוב איזה קירוב לוקחים." + OK
        else:
            fx["solution_md"] = x["solution_md"].rstrip() + OK
        out.append(fx)
    (HERE.parent / "fix_2811_lin_weeks.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    print(len(out))


if __name__ == "__main__":
    main()
