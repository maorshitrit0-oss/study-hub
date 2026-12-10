"""Linear circuits weeks 4-6, his request 10/12/2026: each exam question shown as the ORIGINAL exam picture (with its
drawing), then clickable options א-ד(ה); a click opens the full worked solution with words. Open exam questions get
options made of the results of all their parts (the style of Golan's own multiple-choice exam, תשפ"ו).
Pictures: chapters/linear_exq_crops_1012.json -> publish.yml inspect=exam-crops. Writes chapters/linear_golan_mcq_1012.json
for set-fields. Run: python3 chapters/fixes/linear_golan_mcq_1012.py <exercises.json>"""
import json
import re
import sys
from pathlib import Path

CID = "4bd5c9dc-7a4e-4563-9dc8-4e3cc061a658"
src = Path(__file__).with_name("linear_golan_weeks_1012.py").read_text(encoding="utf-8")
ns = {}
exec(src.split('\nif __name__ == "__main__":')[0], ns)
EX = ns["EX"]
sys.path.insert(0, str(Path(__file__).parent))
from linear_detail_1012 import DATA, SOL  # noqa: E402  (the very detailed versions, 10/12/2026)


def header(q):
    return q.split("\n", 1)[0]


# Options for each exercise: (letter list text, correct letter, note for the picture, "why the others are wrong")
OPTS = {
    # ---- original multiple-choice questions (the exam's own options, same order) ----
    "e50f5349": (r"""**א.** $\frac{V_o}{V_i} = -\left(\frac{R_3}{R_4}+1\right)\frac{R_1}{R_2}$
**ב.** $\frac{V_o}{V_i} = \left(\frac{R_3}{R_4}+1\right)\frac{R_2}{R_1}$
**ג.** $\frac{V_o}{V_i} = -\left(\frac{R_3}{R_4}-1\right)\frac{R_1}{R_2}$
**ד.** $\frac{V_o}{V_i} = -\left(\frac{R_3}{R_4}+1\right)(R_1-R_2)$
**ה.** אף תשובה אינה נכונה""", "א", "", ""),
    "a33e1352": (r"""**א.** $V_{BB}=1.7\text{ V}$
**ב.** $V_{BB}=1.9\text{ V}$
**ג.** $V_{BB}=2.1\text{ V}$
**ד.** $V_{BB}=2.3\text{ V}$
**ה.** אף תשובה אינה נכונה""", "א", "", r"""**למה לא האחרות:** כל $V_{BB}$ גדול יותר נותן $I_B$ גדול יותר, ולכן $I_C=\beta I_B$ גדול מ-5 mA ו-$V_{CE}$ קטן מ-5 V:
- **ב** ($1.9\text{ V}$): $I_B=0.12\text{ mA}$, $I_C=6\text{ mA}$, $V_{CE}=4\text{ V}$.
- **ג** ($2.1\text{ V}$): $I_B=0.14\text{ mA}$, $I_C=7\text{ mA}$, $V_{CE}=3\text{ V}$.
- **ד** ($2.3\text{ V}$): $I_B=0.16\text{ mA}$, $I_C=8\text{ mA}$, $V_{CE}=2\text{ V}$."""),
    "19f1cd14": (r"""**א.** $V_{CE}=2.7\text{ V},\ I_E=0.16\text{ mA},\ A_{mid}=-200$
**ב.** $V_{CE}=1.7\text{ V},\ I_E=0.36\text{ mA},\ A_{mid}=-500$
**ג.** $V_{CE}=4.7\text{ V},\ I_E=0.16\text{ mA},\ A_{mid}=-400$
**ד.** $V_{CE}=2.7\text{ V},\ I_E=0.86\text{ mA},\ A_{mid}=-600$
**ה.** אף תשובה אינה נכונה""", "א", "", ""),
    "107bdb61": (r"""**א.** $A_v=1,\ A_i=\beta,\ R_i=\beta R_L,\ R_o=r_e$
**ב.** $A_v=g_mR_L,\ A_i=\beta,\ R_i=\beta R_L,\ R_o=r_e$
**ג.** $A_v=1,\ A_i=\beta,\ R_i=\beta R_L,\ R_o=R_L$
**ד.** $A_v=1,\ A_i=g_mR_L,\ R_i=\beta R_L,\ R_o=r_e$
**ה.** אף תשובה אינה נכונה""", "א", "", ""),
    "9ab74ccd": (r"""**א.** $I_E=1.6626\text{ mA}$
**ב.** $I_E=2.3556\text{ mA}$
**ג.** $I_E=3.2568\text{ mA}$
**ד.** $I_E=4.4673\text{ mA}$
**ה.** אף תשובה אינה נכונה""", "א", "(במבחן התשובות ממוספרות 1–5; כאן 1=א, 2=ב, 3=ג, 4=ד, 5=ה.)", ""),
    # ---- open questions: options = the results of all the parts ----
    "b0888c44": (r"""**א.** $A_v=3,\ R_{in}=10\text{ k}\Omega$
**ב.** $A_v=-3,\ R_{in}\to\infty$
**ג.** $A_v=3,\ I_{in}=0,\ R_{in}\to\infty$
**ד.** $A_v=3,\ R_{in}=10\text{k}\parallel20\text{k}=6.67\text{ k}\Omega$""", "ג",
                 "נגד ה-$20\\text{ k}\\Omega$ מחובר מהכניסה $V_{in}$ (לפני נגד ה-10k) אל $V_{out}$. הסימונים בכתב יד הם של סטודנט ששמר את המבחן.",
                 r"""**למה לא האחרות:**
- **א** – שוכחת את הזרם בנגד ה-20k. הוא לא זניח: יש עליו מתח $V_{in}-3V_{in}=-2V_{in}$.
- **ב** – שני מהפכים בשרשור נותנים סימן **חיובי**: $(-3)\cdot(-1)=+3$.
- **ד** – מתייחסת ל-20k כאילו הוא לאדמה. אבל קצהו השני ב-$V_{out}=3V_{in}$, ולכן הזרם בו הפוך בכיוונו."""),
    "6ea61996": (r"""**א.** $\omega_0=\dfrac{R}{\sqrt3\,L}$, $|A|_{min}=2$
**ב.** $\omega_0=\dfrac{\sqrt3\,R}{L}$, $|A|_{min}=2$
**ג.** $\omega_0=\dfrac{\sqrt3\,R}{L}$, $|A|_{min}=8$
**ד.** $\omega_0=\dfrac{\sqrt6\,R}{L}$, $|A|_{min}=29$""", "ב", "",
                 r"""**למה לא האחרות:**
- **א** – $\tan60^\circ=\sqrt3$, ולא $\frac1{\sqrt3}$ (זה $\tan30^\circ$).
- **ג** – 8 הוא ההגבר הכולל של שלושת המגברים יחד ($2^3$). השאלה שואלת על **כל מגבר**.
- **ד** – $\sqrt6$ ו-29 הם של מתנד ה-RC הקלאסי, שבו החוליות **מעמיסות** זו את זו. כאן יש מגבר עם התנגדות כניסה אינסופית בין החוליות, ולכן כל חוליה לבד."""),
    "14ab2b4c": (r"""**א.** שינוי $+50\%$ ב-$I_C$; ב-$\beta=150$ הטרנזיסטור נכנס לרוויה; עם $R_E$: $+43.5\%$; ההגבר לא משתנה ($\approx-253$)
**ב.** שינוי $+33\%$ ב-$I_C$; פעיל בכל התחום; עם $R_E$: $+10\%$; הגבר $-253\to-5.4$
**ג.** שינוי $+50\%$ ב-$I_C$; פעיל בכל התחום; עם $R_E$: $0\%$ (יציבות מלאה); הגבר $-253\to-126$
**ד.** שינוי $+50\%$ ב-$I_C$; פעיל בכל התחום; עם $R_E$: $+43.5\%$ (שיפור קטן); הגבר $-253\to\approx-5.4$""", "ד", "",
                 r"""**למה לא האחרות:**
- **א** – ב-$\beta=150$ עדיין $V_{CE}=2.51\text{ V}>0.2\text{ V}$, כלומר פעיל. וגם $R_E$ לא מעוקף משנה את ההגבר מאוד.
- **ב** – 33% הוא השינוי כשמחלקים ב-16.95 (הנקודה החדשה) במקום ב-11.3 (הנקודה המתוכננת).
- **ג** – $R_E=100\ \Omega$ קטן מדי: $(\beta+1)R_E\approx10\text{ k}\Omega$, שהוא רק עשירית מ-$R_B$. לכן השיפור קטן, לא מלא. וההגבר עם $R_E$ הוא בערך $-R_C/R_E\approx-5.6$, לא חצי מהקודם."""),
    "31ee18d8": (r"""**א.** $I_D=0.25\text{ mA}$, $V_{GS}=0.5\text{ V}$; $G\approx-5$; הגורם הדומיננטי: קיטעון
**ב.** $I_D=0.16\text{ mA}$, $V_{DS}=2.8\text{ V}$; $G\approx-8$; הגורם הדומיננטי: קיטעון ב-$0.8\text{ V}$
**ג.** $I_D=0.16\text{ mA}$, $V_{DS}=2.8\text{ V}$; $G\approx-3.96$; הגורם הדומיננטי: יציאה מאות קטן ($|v_o|\approx0.32\text{ V}$)
**ד.** $I_D=0.16\text{ mA}$, $V_{DS}=2.8\text{ V}$; $G\approx-3.96$; הגורם הדומיננטי: טריודה ב-$-1.92\text{ V}$""", "ג",
                 "הערכים בכתב יד על השרטוט הם הנתונים: $V_{DD}=6\\text{ V}$, $R_{G1}=R_{G2}=20\\text{ M}\\Omega$, $k_n=2\\text{ mA/V}^2$ (כמו ברשימת הנתונים).",
                 r"""**למה לא האחרות:**
- **א** – זה השורש השני של המשוואה הריבועית. בו $V_{GS}=0.5\text{ V}<V_T=1\text{ V}$, כלומר הטרנזיסטור כבוי – פסול.
- **ב** – $-8$ הוא $-g_mR_D$ בלי העומס. $R_L=10\text{ k}\Omega$ מחובר במקביל ל-$R_D$ (דרך $C_{C2}$), ולכן $-g_m(R_D\parallel R_L)=-4$.
- **ד** – טריודה היא הגבול **הרחוק** ביותר (1.92 V). הגבול הראשון שפוגשים הוא תנאי האות הקטן (0.32 V)."""),
}


def strip_answer(sol):
    """The old first line "**התשובה: X** – ..." / "**התשובה: X.** ..." / "**התשובה: 1** – ..." is replaced by ours."""
    first, _, rest = sol.partition("\n")
    if first.startswith("**התשובה"):
        tail = re.sub(r"^\*\*התשובה:\s*[^*]*\*\*\s*(–\s*)?", "", first).strip()
        return (tail + "\n" + rest) if tail else rest.lstrip("\n")
    return sol


def build(pref):
    q, s = EX[pref]
    opts, ans, note, why = OPTS[pref]
    img = f"![השאלה מהמבחן המקורי – לחיצה מגדילה](study:materials/{CID}/exq/{{ID}}.png)"
    stem = header(q) + "\n\n" + img + ("\n\n" + note if note else "")
    if pref in DATA:
        stem += "\n\n" + DATA[pref]
    stem += "\n\n**סמן את התשובה הנכונה** (לפתור קודם על דף; הלחיצה פותחת את הפתרון המלא):\n\n" + opts
    body = strip_answer(s).replace("(תשובה 2)", "(תשובה ב)")
    body = re.sub(r"\(הפתרון שהיה כאן קודם[^)]*\)", "", body).strip()
    sol = f"התשובה: **{ans}**\n\n## הפתרון המלא\n\n{body}"
    if why:
        sol += "\n\n" + why
    if pref in SOL:
        sol = f"התשובה: **{ans}**\n\n{SOL[pref]}"
    return stem, sol


if __name__ == "__main__":
    full = json.load(open(sys.argv[1]))
    ids = {x["id"][:8]: x["id"] for x in full}
    out = []
    for p in OPTS:
        q, s = build(p)
        q = q.replace("{ID}", ids[p])
        out += [{"table": "exercises", "id": ids[p], "field": "question_md", "value": q},
                {"table": "exercises", "id": ids[p], "field": "solution_md", "value": s}]
    json.dump(out, open("chapters/linear_golan_mcq_1012.json", "w"), ensure_ascii=False, indent=1)
    print(len(out), "fields")
