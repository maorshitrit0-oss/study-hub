"""Digital week-list exercises verified by hand (28/11/2026 night, his rule: everything he studies is verified).
11 correct as stored (checked marker), 7db431a3 re-solved in the course convention (I=(k/2)... saturation,
k[(Vgs-Vt)Vds - Vds^2/2] triode - as lecture 4 and example 2.2), 4851d57b rewritten from the exam's figure
(A inverter, B XOR3, C NOR4 - same exam as 8bffc5de), display fixes for 9aad29c6 / b2a3d0f1 / c238d701."""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SP = Path("/tmp/claude-0/-home-user-study-hub/07493fa9-fb63-5beb-830d-81523c08fa4e/scratchpad")
OK = "\n\n> 🔎 נבדק מחדש (28/11): כל שלב והתוצאה נבדקו ונמצאו נכונים."
DONE = "\n\n> 🔎 נבדק מחדש (28/11): נפתר מחדש; המספרים חושבו מחדש."
GOOD = ["9a95a6f8", "9a6fc472", "dbcdeadd", "4a92f6c9", "772067ea", "ed75de2a", "dd2ae1a2", "b88208e9", "7aa11f21", "368aabdb"]

S7 = r"""### 📘 מה צריך לדעת קודם
- סימון הקורס: טריודה $I_D=K\left[(V_{GS}-V_T)V_{DS}-\frac12V_{DS}^2\right]$, רוויה $I_D=\frac K2(V_{GS}-V_T)^2$ (כמו בדוגמה 2.2 ובהרצאה 4).
- כניסה גבוהה ⇐ מוצא נמוך ⇐ הטרנזיסטור בטריודה. משוואת המוצא: $V_{out}=V_{DD}-I_DR_D$.

### ✍️ הדרך המלאה (כמו במחברת)
1. $KR_D=0.2\ \frac{\text{mA}}{\text{V}^2}\cdot50\text{ k}\Omega=10\ \text{V}^{-1}$, $V_{GS}-V_T=10-2=8\text{ V}$.
2. $$V_{out}=10-10\left[8V_{out}-\tfrac12V_{out}^2\right]\ \Rightarrow\ 5V_{out}^2-81V_{out}+10=0$$
3. $$V_{out}=\frac{81-\sqrt{81^2-200}}{10}=\frac{81-79.76}{10}$$
✅ $V_{out}\approx0.124\text{ V}$ (בקירוב, כשמזניחים $V_{out}^2$: $\frac{10}{1+80}=0.123\text{ V}$)
4. בדיקה: $V_{DS}=0.124<V_{GS}-V_T=8$ ✔ טריודה.

✅ כן, זו רמת '0' – הרבה מתחת לסף $V_T=2\text{ V}$ של השער הבא.

> ⚠️ בפתרון הקודם עורבבו שני סימונים ($K[2(V_{GS}-V_T)V_{DS}-V_{DS}^2]$) ויצאו $0.0625$ ו-$0.046\text{ V}$ – לא לפי הסימון של הקורס.

💡 **הרעיון:** $V_{OL}$ של מהפך עם נגד = נקודת החיתוך של קו העומס עם אופיין הטריודה; ככל ש-$KR_D$ גדול יותר, $V_{OL}$ קטן יותר."""

Q48 = r"""**שאלה 4** (מבחן, מאמץ חשמלי). שרשרת של שלושה שערים: $A$ מהפך, $B$ – XOR עם שלוש כניסות, $C$ – NOR עם ארבע כניסות. $C_{in}=3\text{ pF}$, $C_{out}=9\text{ pF}$. מצא את המאמץ החשמלי האופטימלי של כל שער ($f_a,f_b,f_c$)."""
S48 = r"""### 📘 מה צריך לדעת קודם (סימון המחברת)
- $F=\frac{C_{out}}{C_{in}}$, $G=\prod g_i$, $H=F\cdot G$, מאמץ לשלב $h=\sqrt[N]{H}$, מאמץ חשמלי $f_i=\frac{h}{g_i}$.
- מאמץ לוגי מטבלת הקורס: מהפך $1$, XOR עם 3 כניסות $12$, NOR עם 4 כניסות $\frac{2\cdot4+1}{3}=3$.

### ✍️ הדרך המלאה (כמו במחברת)
1. $F=\frac{9}{3}=3$, $G=1\cdot12\cdot3=36$, $H=3\cdot36=108$.
2. $h=\sqrt[3]{108}=4.762$.
3. ✅ $f_a=\frac{4.762}{1}=4.76$, $f_b=\frac{4.762}{12}=0.397$, $f_c=\frac{4.762}{3}=1.59$
4. בדיקה: $f_af_bf_c=4.762\cdot0.397\cdot1.587=3=F$ ✓

> ⚠️ בנוסח הקודם נכתב "מהפך, NOR, מהפך" והתוצאה $f_a=108$ – שגוי. סוגי השערים לפי האיור במבחן (אותו מבחן כמו שאלת הגדלים $s_a,s_b,s_c$).

💡 **הרעיון:** קודם $h$ אחד לכל השלבים, ואז $f_i=h/g_i$ – שער "קשה" (מאמץ לוגי גדול) מקבל מאמץ חשמלי קטן."""


def dollar(q):
    """Raw LaTeX in the question text (no $) -> inline math."""
    q = q.replace(r"V_{DD} = 5\text{V}", r"$V_{DD}=5\text{ V}$").replace(r"V_t = 1\text{V}", r"$V_t=1\text{ V}$")
    q = q.replace(r"NM_L = \frac{1}{8}(3V_{DD} + 2V_t)", r"$NM_L=\frac{1}{8}(3V_{DD}+2V_t)$").replace("(NM_L)", "($NM_L$)")
    q = q.replace(r"\frac{\mu_n}{\mu_p} = 2.5", r"$\frac{\mu_n}{\mu_p}=2.5$").replace(r"\left(\frac{W}{L}\right)_n = 2", r"$\left(\frac{W}{L}\right)_n=2$")
    q = q.replace(r", \left(\frac{W}{L}\right)_p?", r", $\left(\frac{W}{L}\right)_p$?")
    return q


def main():
    xs = {x["id"][:8]: x for x in json.loads((SP / "wl_dig.json").read_text(encoding="utf-8"))}
    out = [{"id": xs[k]["id"], "title": xs[k]["title"], "solution_md": xs[k]["solution_md"].rstrip() + OK, "uncertain": False} for k in GOOD]
    out.append({"id": xs["7db431a3"]["id"], "title": xs["7db431a3"]["title"], "solution_md": S7 + DONE, "uncertain": False})
    out.append({"id": xs["4851d57b"]["id"], "title": xs["4851d57b"]["title"], "question_md": Q48, "solution_md": S48 + DONE, "uncertain": False})
    x = xs["9aad29c6"]
    sol = re.sub(r"\n{3,}", "\n\n", x["solution_md"].replace("\\n", "\n")).strip()
    out.append({"id": x["id"], "title": x["title"], "solution_md": sol + OK, "uncertain": False})
    for k in ("b2a3d0f1", "c238d701"):
        x = xs[k]
        sol = x["solution_md"].replace(r"(\mu_n / \mu_p)", r"($\mu_n/\mu_p$)")
        sol = re.sub(r"- א' שגויה עקב טעות בחישוב המונים[^\n]*", lambda m: "- א' שגויה – $1.5\\text{ V}$ לא מתקבל מהנוסחה; ההצבה נותנת $\\frac{17}{8}=2.125\\text{ V}$.", sol)
        out.append({"id": x["id"], "title": x["title"], "question_md": dollar(x["question_md"]), "solution_md": sol.rstrip() + OK, "uncertain": False})
    (HERE.parent / "fix_2811_dig_weeks.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    print(len(out))


if __name__ == "__main__":
    main()
