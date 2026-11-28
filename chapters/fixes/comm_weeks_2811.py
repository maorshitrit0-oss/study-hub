"""Comm week-list exercises verified by hand (28/11/2026 night) against the course files where they exist.
Fixed: 1244f6ba (Pr was 2.76e-10 W / -95.6 dBm; correct 1.73e-8 W / -47.6 dBm, SNR 52.4 dB), 8d0f366a (F_total 99.4
= 20.0 dB, not 13 dB), 116e9732 (the booklet has fc = 0.1 MHz -> f_BPF = 40 kHz, the booklet's own answer),
39b0771c / b7d9fa2b (hollow: solved; b7d9fa2b's method reproduces the sister exam's official option 30.37 dB),
007ca677 part d (201.9 km), part e unverifiable -> flagged; 9e0050ab: the exam (תש"ף ב' מועד ב' Q14) has
4 sin(7pi 1e4 t) -> 880 kHz, option ג. The other 21 checked as correct."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SP = Path("/tmp/claude-0/-home-user-study-hub/07493fa9-fb63-5beb-830d-81523c08fa4e/scratchpad")
OK = "\n\n> 🔎 נבדק מחדש (28/11): כל שלב והתוצאה נבדקו ונמצאו נכונים."
DONE = "\n\n> 🔎 נבדק מחדש (28/11): נפתר מחדש; המספרים חושבו מחדש."

S1244 = r"""### 📘 מה צריך לדעת קודם
- נוסחת פריס לקישור: $\frac{P_r}{P_t}=G_tG_r\left(\frac{\lambda}{4\pi d}\right)^2$; ב-dB: $P_r=P_t+G_t+G_r-20\log_{10}\frac{4\pi d}{\lambda}$.
- $G=10^{G_{dB}/10}$; $1\text{ W}=30\text{ dBm}$.

### ✍️ הדרך המלאה (כמו במחברת)
**(א)** $G_t=10^{0.6}=3.98$, $G_r=10^{0.8}=6.31$:
$$\left(\frac{0.33}{4\pi\cdot1000}\right)^2=(2.626\cdot10^{-5})^2=6.90\cdot10^{-10}$$
$$P_r=1\cdot3.98\cdot6.31\cdot6.90\cdot10^{-10}$$
✅ $P_r\approx1.73\cdot10^{-8}\text{ W}$

**(ב)** $20\log_{10}\frac{4\pi\cdot1000}{0.33}=91.6\text{ dB}$:
$$P_r=30+6+8-91.6$$
✅ $P_r\approx-47.6\text{ dBm}$ (בדיקה: $10\log_{10}(1.73\cdot10^{-5}\text{ mW})=-47.6$ ✓)

**(ג)** $$\text{SNR}=-47.6-(-100)$$
✅ $\text{SNR}\approx52.4\text{ dB}$

> ⚠️ בפתרון הקודם יצא $2.76\cdot10^{-10}\text{ W}$ ו-$-95.6\text{ dBm}$ – טעות חישוב (פי 60 ו-48 dB).

💡 **הרעיון:** ב-dB הכול חיבור וחיסור; הבדיקה ההפוכה (ליניארי ⇐ dBm) תופסת טעויות."""

S8d0 = r"""### 📘 מה צריך לדעת קודם
- מנחת פסיבי: $G=\frac1L$, $F=L$. פריס (ליניארי): $F=F_1+\frac{F_2-1}{G_1}+\frac{F_3-1}{G_1G_2}+\frac{F_4-1}{G_1G_2G_3}$.

### ✍️ הדרך המלאה (כמו במחברת)
1. $L_1=0.2\cdot50=10\text{ dB}$ ⇐ $G_1=0.1$, $F_1=10$. $L_3=0.2\cdot95=19\text{ dB}$ ⇐ $G_3=0.0126$, $F_3=79.4$.
2. $G_2=1000$, $F_2=10^{0.3}=2$; $G_4=10^{4.2}$, $F_4=100$.
3. ✅ $G_{tot}=-10+30-19+42=43\text{ dB}$
4. $$F=10+\frac{2-1}{0.1}+\frac{79.4-1}{0.1\cdot1000}+\frac{100-1}{0.1\cdot1000\cdot0.0126}=10+9.95+0.78+78.6$$
✅ $F_{tot}\approx99.4\ \Rightarrow\ 20.0\text{ dB}$

> ⚠️ בפתרון הקודם נכתב $F\approx20$ ⇐ $13\text{ dB}$ – טעות: ה-20 הוא ה-**dB**; בליניארי זה 99.4. האיבר האחרון ($78.6$) גדול כי אחרי המנחת השני ההגבר המצטבר הוא רק $1.26$.

💡 **הרעיון:** מנחת בכניסה מוסיף את עצמו ישר ל-$F$; מנחת ארוך באמצע "מבטל" את ההגבר שלפניו ומגדיל את תרומת המגבר שאחריו."""

Q116 = r"""**שאלה 5.1.1** (חוברת התרגילים, ממבחן תשס"ד). מערכת Stereo משדרת בו-זמנית $R(t)$ (ימין) ו-$L(t)$ (שמאל) באפנון IQ:
$$L(t)=\text{sinc}^2(Bt),\qquad R(t)=2\,\text{sinc}(Bt)\cos(3\pi Bt),\qquad B=10\text{ kHz},\quad f_c=0.1\text{ MHz}$$
א. שרטט את $R(t)$, $L(t)$ ואת אות השידור $y(t)$ במישור התדר. מהו רוחב הסרט של השידור?
ב. האות נקלט במקלט Super Heterodyne עם $f_{LO}=60\text{ kHz}$. מהו תדר ההכוונה של ה-BPF (תדר הביניים)?"""
S116 = r"""### 📘 מה צריך לדעת קודם
- $\text{sinc}^2(Bt)\leftrightarrow\frac1B\Lambda\left(\frac fB\right)$ – משולש עד $|f|=B$. $\text{sinc}(Bt)\leftrightarrow\frac1B\text{rect}\left(\frac fB\right)$ – עד $\frac B2$; כפל ב-$\cos(3\pi Bt)$ מזיז ל-$\pm\frac{3B}{2}$.
- אפנון IQ: $y(t)=R(t)\cos(2\pi f_ct)-L(t)\sin(2\pi f_ct)$ – שני האותות סביב $f_c$.

### ✍️ הדרך המלאה (כמו במחברת)
**א.** $L(f)$: משולש ב-$|f|\le B$. $R(f)=\frac1B\left[\text{rect}\left(\frac{f-1.5B}{B}\right)+\text{rect}\left(\frac{f+1.5B}{B}\right)\right]$ – בין $B$ ל-$2B$ (ובצד השלילי). הרחב מביניהם: $2B$ ⇐ סביב $f_c$ מ-$f_c-2B$ עד $f_c+2B$:
✅ $BW=4B=40\text{ kHz}$

**ב.** $$f_{BPF}=f_{IF}=f_c-f_{LO}=100-60$$
✅ $f_{BPF}=40\text{ kHz}$ (כמו בפתרון שבחוברת)

> ⚠️ בנוסח הקודם נכתב $f_c=1.0\text{ MHz}$ והתשובה $940\text{ kHz}$ – בחוברת $f_c=0.1\text{ MHz}$.

💡 **הרעיון:** ב-IQ שני האותות יושבים על אותו תדר – רוחב הסרט נקבע לפי הרחב מביניהם; ההטרודין רק מזיז את הכול ל-$f_c-f_{LO}$."""

S39 = r"""התשובה: **ג**

### 📘 מה צריך לדעת קודם
- לפי האיור: **מנחת** ($6\text{ dB}$) ⇐ מגבר 1 ($G=20\text{ dB}$, $F=10\text{ dB}$) ⇐ **מנחת** ($6\text{ dB}$) ⇐ מגבר 2 ($G=20\text{ dB}$, $F=20\text{ dB}$). בדיקה: $-6+20-6+20=28\text{ dB}$ ✓, ופריס נותן $F=55.6\approx56$ ✓ – כמו בנתונים.
- מנחת: $G=\frac1L$, $F=L$. ההגבר הכולל לא תלוי בסדר.

### ✍️ הדרך המלאה (כמו במחברת)
ליניארי: $L=10^{0.6}=3.98$, $G_1=G_2=100$, $F_1=10$, $F_2=100$.
**אחרי ההחלפה:** מנחת ⇐ מגבר ($F=100$) ⇐ מנחת ⇐ מגבר ($F=10$):
$$F=3.98+\frac{100-1}{1/3.98}+\frac{3.98-1}{100/3.98}+\frac{10-1}{100/3.98^2}=3.98+394.0+0.12+1.43=399.5$$
✅ $F_{tot}=10\log_{10}399.5\approx26\text{ dB}$, $G_{tot}=28\text{ dB}=631$ ⇐ **ג**.

**למה לא האחרות:** א – לא חישב את פריס מחדש; ב – ההגבר לא משתנה; ד – הגבר שגוי.

💡 **הרעיון:** בפריס השלב הראשון קובע. המגבר הרועש בכניסה (ועוד אחרי מנחת) מעלה את $F$ מ-$17.5$ ל-$26\text{ dB}$."""

S_b7 = r"""התשובה: **ב**

### 📘 מה צריך לדעת קודם
- אות AM: $s(t)=[A+x(t)]\cos(2\pi f_ct)$, $x(t)=A_0\cos(2\pi f_0t)+A_1\cos(2\pi f_1t)$, $f_0=10\text{ kHz}$, $f_1=20\text{ kHz}$ (מהשאלות הקודמות).
- נצילות: $\eta=\frac{P_x}{A^2+P_x}$, $P_x=\frac{A_0^2+A_1^2}{2}$.
- גלאי קוהרנטי: $\text{SNR}_{out}=\eta\cdot\frac{P_R}{N_0W}$, $N_0=kT_0F$, $W=f_{max}$ של המידע. ב-dB: $N_0W=-174+F_{dB}+10\log_{10}W$.

### ✍️ הדרך המלאה (כמו במחברת)
1. $P_x=\frac{1+1}{2}=1$, $\eta=\frac{1}{4+1}=0.2\ (-7.0\text{ dB})$.
2. $N_0W=-174+3+10\log_{10}(2\cdot10^4)=-174+3+43.0=-128.0\text{ dBm}$.
3. $\frac{P_R}{N_0W}=-92+128.0=36.0\text{ dB}$.
4. $\text{SNR}_{out}=36.0-7.0$
✅ $\text{SNR}_{out}\approx29\text{ dB}$ ⇐ **ב**

(אותה שיטה בגרסה השנייה של המבחן – $A=1.5$, $A_0=1$, $A_1=0.5$, $F_R=2\text{ dB}$ – נותנת $30.37\text{ dB}$, בדיוק התשובה שם.)

💡 **הרעיון:** ב-AM רק חלק $\eta$ מההספק נושא מידע – ה-SNR במוצא קטן מה-SNR של הערוץ בדיוק בפקטור הזה."""

Q9e = r"""נתון אות מאופנן זווית $x(t)=A\cos\left(2.5\cdot10^9\pi t+2\sin(2\pi10^5t)+4\sin(7\pi10^4t)\right)$. רוחב הסרט הינו:

**א.** $BW=440\text{ kHz}$

**ב.** $BW=640\text{ kHz}$

**ג.** $BW=880\text{ kHz}$

**ד.** $BW=960\text{ kHz}$"""
S9e = r"""התשובה: **ג**

### 📘 מה צריך לדעת קודם
- לכל טון $\beta_k\sin(2\pi f_kt)$ בפאזה – סטיית תדר $\beta_kf_k$; במקרה הגרוע הן מצטברות.
- קרסון: $BW=2(\Delta f+f_{max})$.

### ✍️ הדרך המלאה (כמו במחברת)
1. $2\sin(2\pi\cdot10^5t)$: $f_1=100\text{ kHz}$, $\beta_1=2$ ⇐ $200\text{ kHz}$.
2. $4\sin(7\pi\cdot10^4t)$: $f_2=35\text{ kHz}$, $\beta_2=4$ ⇐ $140\text{ kHz}$.
3. $\Delta f=340\text{ kHz}$, $f_{max}=100\text{ kHz}$:
$$BW=2(340+100)$$
✅ $BW=880\text{ kHz}$ ⇐ **ג**

> הנוסח כאן לפי המבחן (תש"ף סמסטר ב', מועד ב', שאלה 14). בנוסח הקודם היה $4\sin(5\pi10^5t)$ – טעות העתקה.

💡 **הרעיון:** סכום הסטיות של כל הטונים + התדר הגבוה ביותר."""


def main():
    xs = {x["id"][:8]: x for x in json.loads((SP / "wl_comm.json").read_text(encoding="utf-8"))}
    out = []
    for k, x in xs.items():
        fx = {"id": x["id"], "title": x["title"], "uncertain": False}
        if k == "1244f6ba":
            fx["solution_md"] = S1244 + DONE
        elif k == "8d0f366a":
            fx["solution_md"] = S8d0 + DONE
        elif k == "116e9732":
            fx.update(question_md=Q116, solution_md=S116 + DONE)
        elif k == "39b0771c":
            fx["solution_md"] = S39 + DONE
        elif k == "b7d9fa2b":
            fx["solution_md"] = S_b7 + DONE
        elif k == "007ca677":
            sol = x["solution_md"].replace(r"$\text{MDS}_2 = -174 + 60 + 3.06 + 10 = -100.94\text{ dBm} \approx -100\text{ dBm}$", r"$\text{MDS}_2 = -174 + 60 + 3.07 + 10 = -100.93\text{ dBm}$")
            sol = sol.replace(r"$d_{\text{max2}} = \frac{0 - (-100)}{0.5}$", r"$d_{\text{max2}} = \frac{0 - (-100.93)}{0.5}$")
            sol = sol.replace(r"✅ $d_{\text{max2}} = 200\text{ km}$", r"✅ $d_{\text{max2}} \approx 202\text{ km}$ (פחות מ-$206\text{ km}$: הקדם-מגבר, $F=3\text{ dB}$, רועש יותר מהמקלט עצמו, $F\approx1\text{ dB}$, ולכן הוא מקצר את הטווח)")
            sol = sol.rstrip() + "\n\n> ⚠️ סעיף ה: הנתונים שבשאלה לא מספיקים כדי לאמת את חישוב המשיב (למשל מאיפה $\\text{SNR}_1=7\\text{ dB}$). סעיפים א–ד נבדקו."
            fx["solution_md"], fx["uncertain"] = sol + "\n\n> 🔎 נבדק מחדש (28/11): סעיפים א–ד נבדקו ותוקנו.", True
        else:
            fx["solution_md"] = x["solution_md"].rstrip() + OK
        out.append(fx)
    out.append({"id": "9e0050ab-027f-4f71-9e46-2d670026445b", "title": "תרגיל 1", "question_md": Q9e, "solution_md": S9e + "\n\n> 🔎 נבדק מחדש (28/11): נבדק מול טופס המבחן.", "uncertain": False})
    (HERE.parent / "fix_2811_comm_weeks.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    print(len(out))


if __name__ == "__main__":
    main()
