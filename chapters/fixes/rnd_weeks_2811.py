"""Random signals week-list exercises verified by hand (28/11/2026 night). Exam items with the lecturer's official
solution were compared, lesson items re-derived. Fixed: 451937da part א (U_t may be a NON-linear function of Y_t ->
the order cannot be determined in general; with Y=sign(X) it is linear in Y_t -> A<=B), parts ב/ג given explicitly;
9a4d8704 question text was garbled; 4acf12fb \tint, 5ad8561c \f_0 (shown red). 890a8285 stays flagged (the
reconstructions of the exam disagree on 3 vs 1/3)."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SP = Path("/tmp/claude-0/-home-user-study-hub/07493fa9-fb63-5beb-830d-81523c08fa4e/scratchpad")
OK = "\n\n> 🔎 נבדק מחדש (28/11): כל שלב והתוצאה נבדקו ונמצאו נכונים."
DONE = "\n\n> 🔎 נבדק מחדש (28/11): נפתר מחדש."

S45 = r"""### 📘 מה צריך לדעת קודם
- $V_t$: המסנן **הלינארי** האופטימלי – משתמש בכל התהליך $\{Y_s\}$, אבל רק בצירופים לינאריים.
- $U_t=E[X_t\mid Y_t]$: המשערך האופטימלי **הכללי** (כל פונקציה, גם לא לינארית) – אבל רק מ-$Y_t$ אחד.

### ✍️ הדרך המלאה (כמו במחברת)
**א.** ✅ **לא ניתן לקבוע באופן כללי.** כל אחד יכול לנצח:
- אם $X_t=Y_t^2$ (ו-$Y$ גאוסי, תוחלת 0): $U_t=Y_t^2$ ⇐ $B=0$, אבל כל צירוף לינארי של $Y$ לא מתואם עם $Y_t^2$ ⇐ $A=\text{Var}(X_t)>0$ ⇐ $A>B$.
- אם $X_t=Y_{t-1}$ ו-$Y$ לבן: $V_t=Y_{t-1}$ ⇐ $A=0$, אבל $Y_t$ לבד לא אומר כלום ⇐ $B=\text{Var}(X_t)>0$ ⇐ $A<B$.

**ב.** $\sigma_X^2=\int S_X\,df=2C$. $Y_t=\text{sign}(X_t)$ ⇐ אם $Y_t=1$ אז $X_t>0$:
$$U_t=E[X_t\mid Y_t]=E[X_t\mid X_t>0]\cdot Y_t=\sigma_X\sqrt{\tfrac2\pi}\,Y_t$$
✅ $U_t=\sqrt{\tfrac{2}{\pi}}\sqrt{2C}\;Y_t=2\sqrt{\tfrac{C}{\pi}}\;Y_t$ (או באינטגרל: $E[X\mid X>0]=\frac{\int_0^\infty x f_X(x)dx}{1/2}$)

**ג.** $\hat X_t=aY_t$, $a=\frac{E[X_tY_t]}{E[Y_t^2]}=\frac{E|X_t|}{1}=\sigma_X\sqrt{\tfrac2\pi}$:
✅ אותו משערך: $2\sqrt{\tfrac{C}{\pi}}\;Y_t$ – כי $Y_t$ מקבל רק $\pm1$, וכל פונקציה שלו (עם תוחלת 0) היא לינארית בו.

**ד.** ✅ $A\le B$: לפי ג, $U_t$ הוא בעצמו מסנן לינארי (מסנן $a\,\delta(t)$), ו-$V_t$ הוא הטוב ביותר מבין כל המסננים הלינאריים.

> ⚠️ בפתרון הקודם נכתב בסעיף א "$A\le B$" – זה נכון רק כש-$U_t$ לינארי ב-$Y_t$ (כמו בסעיף ד), לא באופן כללי.

💡 **הרעיון:** "לינארי על הרבה מידע" מול "כל פונקציה על מעט מידע" – אין סדר קבוע ביניהם; כשהמדידה בינארית, המשערך הכללי כבר לינארי."""

Q9a = r"""תהי $X_k$ סדרה של משתנים אקראיים IID גאוסיים $N(0,\sigma^2)$, ו-$N(t)$ תהליך פואסון בקצב $\lambda$, בלתי תלוי בהם. נגדיר $Y(t)=\sum_{k=1}^{N(t)}X_k$. מצאו את הפונקציה האופיינית של $Y(t)$ והסבירו האם התהליך גאוסי."""


def main():
    xs = {x["id"][:8]: x for x in json.loads((SP / "wl_rnd.json").read_text(encoding="utf-8"))}
    out, seen = [], set()
    for k, x in xs.items():
        if x["id"] in seen:
            continue
        seen.add(x["id"])
        if k == "890a8285":
            continue
        fx = {"id": x["id"], "title": x["title"], "uncertain": False}
        sol = x["solution_md"]
        if k == "451937da":
            fx["solution_md"] = S45 + DONE
        else:
            if k == "9a4d8704":
                fx["question_md"] = Q9a
            if k == "4acf12fb":
                sol = sol.replace(r"\tint", r"\int")
            if k == "5ad8561c":
                fx["question_md"] = x["question_md"].replace(r"-\f_0", r"-f_0")
                sol = sol.replace(r"-\f_0", r"-f_0")
            fx["solution_md"] = sol.rstrip() + OK
        out.append(fx)
    (HERE.parent / "fix_2811_rnd_weeks.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    print(len(out))


if __name__ == "__main__":
    main()
