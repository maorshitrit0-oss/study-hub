"""Micro week-list exercises verified by hand (28/11/2026 night). All answers right; fixes: 02a1d663 formula (happy
is shifted by 4; '|' not '‖'), 1c4c7eae parts ג/ד had no numbers (5 and 2), bd825270 the ADC truncates (2021.79 ->
2021, rounding would give 2022), 4fc5ce05 options' $ misplaced, 18d0f4b0 rewritten (8N1 and 7E1 are both 10-bit
frames - no framing error, the parity bit is read as data / data bit 7 as parity)."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SP = Path("/tmp/claude-0/-home-user-study-hub/07493fa9-fb63-5beb-830d-81523c08fa4e/scratchpad")
OK = "\n\n> 🔎 נבדק מחדש (28/11): כל שלב והתוצאה נבדקו ונמצאו נכונים."
FIX = "\n\n> 🔎 נבדק מחדש (28/11): נבדק ותוקן."

S18 = r"""### 📘 מה צריך לדעת קודם
- מסגרת UART: ביט התחלה (0) ⇐ ביטי מידע (LSB קודם) ⇐ ביט זוגיות (אם יש) ⇐ ביט עצירה (1).
- **8N1**: 8 ביטי מידע, בלי זוגיות, ביט עצירה אחד ⇐ $1+8+0+1=10$ ביטים.
- **7E1**: 7 ביטי מידע, זוגיות זוגית (Even), ביט עצירה אחד ⇐ $1+7+1+1=10$ ביטים.

### ✍️ הדרך המלאה (כמו במחברת)
1. **אורך המסגרת זהה** (10 ביטים) ⇐ ביט העצירה נופל באותו מקום, ולכן אין שגיאת מסגרת (Framing).
2. **צד 8N1 משדר, צד 7E1 קולט:** הקולט לוקח את 7 הביטים הראשונים כמידע, ואת ביט המידע השמיני (ה-MSB) מפרש כביט זוגיות ⇐ בערך בחצי מהתווים **שגיאת זוגיות**, ותו שה-MSB שלו 1 מאבד אותו.
3. **צד 7E1 משדר, צד 8N1 קולט:** הקולט לוקח 8 ביטי מידע – 7 האמיתיים **ועוד ביט הזוגיות** כ-MSB ⇐ תווים שמספר האחדות בהם אי-זוגי מתקבלים עם $+128$ (למשל `'C'`=`0x43`, שלוש אחדות, מתקבל כ-`0xC3`) – **מידע משובש** בלי שום הודעת שגיאה.

✅ התקשורת לא תעבוד: בצד אחד שגיאות זוגיות, בצד השני תווים שגויים. הפתרון – אותן הגדרות בשני הצדדים (וגם אותו Baud Rate).

💡 **הרעיון:** ב-UART אין שעון משותף ואין "משא ומתן" – שני הצדדים חייבים להסכים מראש על המסגרת."""


def main():
    xs = {x["id"][:8]: x for x in json.loads((SP / "wl_micro.json").read_text(encoding="utf-8"))}
    out = []
    for k, x in xs.items():
        fx = {"id": x["id"], "title": x["title"], "uncertain": False}
        sol, tail = x["solution_md"], OK
        if k == "02a1d663":
            sol = sol.replace(r"\text{data} = (\text{size} \ll 5) \| \text{happy} \| \text{age}",
                              r"\text{data} = (\text{size} \ll 5)\ |\ (\text{happy} \ll 4)\ |\ \text{age}")
            sol = sol.replace("ב. ללא איפוס", "ב. ✅ הנכון: `data = (data & ~AGE_MASK) | (6 & AGE_MASK);` ⇐ `0x76`. ללא איפוס")
            tail = FIX
        if k == "1c4c7eae":
            sol = sol.replace("ולכן הספירה תהיה תלויה במהירות הריצה של הלולאה ולא במספר הלחיצות האמיתי.",
                              "ולכן הספירה תהיה תלויה במהירות הריצה של הלולאה ולא במספר הלחיצות האמיתי.\n\n✅ עבור הסדרה `H H L L L H L H H L` – כל `L` נספר: `count = 5` (במקום 3), והלד דולק (5 אי-זוגי).")
            sol = sol.replace("### ד. תיקון קפיצות מגע (Debounce)",
                              "### ד. תיקון קפיצות מגע (Debounce)\n✅ ב-`H L H L L L H` יש **שני** קצוות יורדים (סיבוב 2 וסיבוב 4) ⇐ `count` גדל ב-**2** – לחיצה אחת נספרת פעמיים.\n")
            tail = FIX
        if k == "bd825270":
            sol = sol.replace(r"**תוצאה:** ✅ $\text{Code} \approx 2021$",
                              r"**תוצאה:** ✅ $\text{Code}=2021.79$ ⇐ ה-ADC **קוטם** (לוקח את המדרגה שהמתח כבר עבר) ⇐ $2021$")
            sol = sol.replace("**א.** נכון, זו התוצאה המדויקת לאחר עיגול.", "**א.** נכון – החלק השלם של $2021.79$ (עיגול רגיל היה נותן $2022$, שלא מופיע).")
            tail = FIX
        if k == "4fc5ce05":
            q = x["question_md"]
            for L in "אבגד":
                q = q.replace(f"**{L}.$** ", f"**{L}.** $")
            fx["question_md"] = q
            tail = FIX
        if k == "254b3666":
            sol = sol.rstrip() + "\n\n> הערה: זה לפי 9600 ביטים **של מידע** בשנייה. ב-UART עם 8N1 כל בית תופס 10 ביטים (התחלה + עצירה) ⇐ בפועל $\\frac{921{,}600\\cdot10}{9600}=960$ שניות."
        if k == "18d0f4b0":
            sol, tail = S18, "\n\n> 🔎 נבדק מחדש (28/11): נכתב מחדש."
        fx["solution_md"] = sol.rstrip() + tail
        out.append(fx)
    (HERE.parent / "fix_2811_micro_weeks.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    print(len(out), sum(1 for o in out if "נבדק ותוקן" in o["solution_md"] or "נכתב מחדש" in o["solution_md"]))


if __name__ == "__main__":
    main()
