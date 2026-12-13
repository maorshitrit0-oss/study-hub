"""Waves – practice exam 1 in the course format (his request 13/12/2026): 2 h, 3 open questions 30/30/40; reservist
"הערכה חלופית": Q1 and Q2 – answer 4 of 5 parts (7.5 each), Q3 – all parts. Every question is a twin of an example
solved in the lectures / practices (the lecturer: the exam will be very similar to them). Numbers checked in Python.
Writes chapters/waves_mock1_1312.json = [{ord, title, topic, question_md, solution_md}]."""
import json
from pathlib import Path

ALT = ("> 🪖 **הערכה חלופית (מילואים):** בשאלה זו עונים על **4 מתוך 5** סעיפים (7.5 נק' כל אחד). "
       "לרשום בראש התשובה אילו 4 סעיפים נבחרו. בתרגול – לפתור את כל ה-5.")
ALT3 = "> 🪖 **הערכה חלופית (מילואים):** בשאלה 3 עונים על **כל** הסעיפים."
HEAD = ("**🎯 מבחן תרגול 1 – גלים ומערכות מפולגות** · 2 שעות · 3 שאלות (30/30/40) · מצורפים דף הנוסחאות של הקורס "
        "ודיאגרמת סמית.\n\n")
NOTE = ("\n\n> ✍️ קודם לפתור במחברת עם שעון (כ-35 דק' לשאלות 1–2, כ-45 דק' לשאלה 3), ורק אז לפתוח רמזים ופתרון.")

Q = []

# ---------------------------------------------------------------- Q1
Q.append(dict(
    title="🎯 מבחן תרגול 1 · שאלה 1 (30 נק') · גל מישורי בתווך מפסיד",
    topic="גל מישורי בתווך מפסיד",
    question_md=HEAD + r"""### שאלה 1 (30 נקודות)
> 📌 תאום של התרגיל הפתור מהרצאה 2 (גל ב-1 GHz בתווך עם $\varepsilon=4\varepsilon_0$) ושל תרגיל המטוס והצוללת מתרגול 2.

גל מישורי בתדר $f=500\ \text{MHz}$ מתקדם בכיוון $+\hat z$ בתווך עם הנתונים:
$$\mu=\mu_0,\qquad \varepsilon=9\varepsilon_0,\qquad \sigma=0.2\ \text{S/m}$$
במישור $z=0$ משרעת השדה החשמלי היא $E_0=50\ \text{V/m}$, בכיוון $\hat x$, עם פאזה אפס.

**א.** חשבו את טנגנס ההפסדים וסווגו את התווך (חסר הפסדים / דל הפסדים / כללי / מוליך טוב). נמקו.

**ב.** חשבו את קבוע הניחות $\alpha$, קבוע הפאזה $\beta$, אורך הגל $\lambda$ ומהירות הפאזה $v_p$. השוו ל-$\lambda$ ו-$v_p$ שהיו מתקבלים אילו התווך היה חסר הפסדים.

**ג.** רשמו את השדה החשמלי הממשי $\vec{\mathcal E}(z,t)$, ומצאו את משרעתו ב-$z=10\ \text{cm}$. מהו הניחות ב-$\text{dB/m}$?

**ד.** חשבו את עומק החדירה $\delta_s$, ואת המרחק שבו משרעת השדה יורדת ל-$1\%$ מערכה ב-$z=0$.

**ה.** חשבו את העכבה המרוכבת $\eta_c$, רשמו את השדה המגנטי הממשי $\vec{\mathcal H}(z,t)$, וחשבו את צפיפות ההספק הממוצעת $\vec S_{avg}$ ב-$z=0$.

""" + ALT + NOTE,
    solution_md=r"""💡 רמז 1: לפני כל נוסחה – $\tan\delta=\frac{\sigma}{\omega\varepsilon}$. הערך קובע איזו שורה בטבלת התווכים לוקחים.

💡 רמז 2: יצא $\tan\delta\approx0.8$ – לא $\ll1$ ולא $\gg1$, לכן אין קירובים: נוסחאות ה"כללי" עם $\sqrt{\sqrt{1+x^2}\mp1}$, כמו בהרצאה 2.

💡 רמז 3: $\vec{\mathcal H}$: כיוון $\hat k\times\hat e_E=\hat z\times\hat x=\hat y$; משרעת $E_0/|\eta_c|$; ו-$\vec{\mathcal H}$ **מפגר** ב-$\theta_\eta$ אחרי $\vec{\mathcal E}$.

## 📄 הנוסחאות שצריך (דף הנוסחאות של הקורס, סעיפים 5–6)
- נוסחה 1 – טנגנס הפסדים: $\tan\delta=\dfrac{\sigma}{\omega\varepsilon}$ (סעיף 5)
- נוסחה 2 – תווך כללי: $\alpha=\omega\sqrt{\frac{\mu\varepsilon}{2}}\sqrt{\sqrt{1+x^2}-1}$, $\ \beta=\omega\sqrt{\frac{\mu\varepsilon}{2}}\sqrt{\sqrt{1+x^2}+1}$ (סעיף 5, שורת "כללי")
- נוסחה 3 – $\lambda=\frac{2\pi}{\beta}$, $v_p=\frac{\omega}{\beta}$, $\delta_s=\frac1\alpha$, $\alpha_{dB/m}=8.686\,\alpha$ (סעיף 5)
- נוסחה 4 – עכבה: $\eta_c=\sqrt{\dfrac{j\omega\mu}{\sigma+j\omega\varepsilon}}=\dfrac{\eta}{\left(1-j\tan\delta\right)^{1/2}}$, כלומר $|\eta_c|=\dfrac{\eta}{(1+\tan^2\delta)^{1/4}}$, $\theta_\eta=\frac12\arctan(\tan\delta)$ (סעיף 5)
- נוסחה 5 – $\tilde H=\frac1{\eta_c}\hat k\times\tilde E$ ו-$|\vec S_{avg}|=\dfrac{|E_0|^2}{2|\eta_c|}e^{-2\alpha z}\cos\theta_\eta$ (סעיף 6)

## 🧭 התוכנית
תדר זוויתי ← $\tan\delta$ ← סיווג ← $\alpha,\beta$ ← כתיבת השדה ← $\eta_c$ ← $\vec{\mathcal H}$ והספק. זה בדיוק סדר הפתרון של הדוגמה מהרצאה 2.

## סעיף א – סיווג התווך
$$\omega=2\pi f=2\pi\cdot5\cdot10^{8}=3.1416\cdot10^{9}\ \text{rad/s}$$
$$\omega\varepsilon=3.1416\cdot10^{9}\cdot9\cdot8.854\cdot10^{-12}=0.2504\ \text{S/m}$$
$$\tan\delta=\frac{\sigma}{\omega\varepsilon}=\frac{0.2}{0.2504}=0.799\approx0.8$$
**מסקנה:** $0.8$ הוא בסדר גודל של $1$ – לא $\ll1$ (דל הפסדים) ולא $\gg1$ (מוליך טוב). התווך **מפסיד כללי** (זרם ההולכה וזרם ההעתקה באותו סדר גודל), ולכן מחשבים בנוסחאות המדויקות.

## סעיף ב – $\alpha$, $\beta$, $\lambda$, $v_p$
המקדם המשותף:
$$\omega\sqrt{\frac{\mu\varepsilon}{2}}=\frac{\omega\sqrt{\varepsilon_r}}{c\sqrt2}=\frac{3.1416\cdot10^{9}\cdot3}{3\cdot10^{8}\cdot1.4142}=22.23\ \text{1/m}$$
$$\sqrt{1+x^2}=\sqrt{1+0.799^2}=\sqrt{1.638}=1.280$$
$$\alpha=22.23\cdot\sqrt{1.280-1}=22.23\cdot0.529=11.76\ \text{Np/m}$$
$$\beta=22.23\cdot\sqrt{1.280+1}=22.23\cdot1.510=33.57\ \text{rad/m}$$
$$\lambda=\frac{2\pi}{\beta}=\frac{6.2832}{33.57}=0.187\ \text{m}=18.7\ \text{cm},\qquad v_p=\frac{\omega}{\beta}=\frac{3.1416\cdot10^9}{33.57}=9.36\cdot10^{7}\ \text{m/s}$$
**השוואה לחסר הפסדים:** $v_p=\frac{c}{\sqrt{\varepsilon_r}}=10^{8}\ \text{m/s}$, $\lambda=\frac{v_p}{f}=20\ \text{cm}$. ההפסדים **מגדילים** את $\beta$ (מ-$31.4$ ל-$33.6$), ולכן הגל איטי יותר ואורך הגל קצר יותר.

## סעיף ג – השדה החשמלי, משרעת ב-10 ס"מ, ניחות ב-dB
$$\vec{\mathcal E}(z,t)=50\,e^{-11.76z}\cos\left(3.14\cdot10^{9}t-33.57z\right)\hat x\ \ \text{V/m}$$
ב-$z=0.1\ \text{m}$:
$$|\vec{\mathcal E}|=50\,e^{-11.76\cdot0.1}=50\,e^{-1.176}=50\cdot0.3085=15.4\ \text{V/m}$$
$$\alpha_{dB/m}=8.686\cdot11.76=102.2\ \text{dB/m}$$
(כלומר כל 10 ס"מ האות יורד בכ-$10.2$ dB.)

## סעיף ד – עומק חדירה ומרחק ל-1%
$$\delta_s=\frac1\alpha=\frac1{11.76}=0.085\ \text{m}=8.5\ \text{cm}$$
המשרעת ב-1%: $e^{-\alpha z}=0.01\Rightarrow z=\dfrac{\ln100}{\alpha}=\dfrac{4.605}{11.76}=0.392\ \text{m}=39.2\ \text{cm}$ (כלומר כ-$4.6\,\delta_s$).

## סעיף ה – $\eta_c$, $\vec{\mathcal H}$, $\vec S_{avg}$
העכבה בלי הפסדים: $\eta=\frac{\eta_0}{\sqrt{\varepsilon_r}}=\frac{376.7}{3}=125.6\ \Omega$.
$$|\eta_c|=\frac{125.6}{(1+0.799^2)^{1/4}}=\frac{125.6}{1.131}=111.0\ \Omega,\qquad \theta_\eta=\tfrac12\arctan(0.799)=\tfrac12\cdot0.674=0.337\ \text{rad}=19.3^\circ$$
$$\eta_c=111.0\,e^{j0.337}\ \Omega$$
כיוון: $\hat z\times\hat x=\hat y$. משרעת: $H_0=\frac{50}{111.0}=0.450\ \text{A/m}$.
$$\vec{\mathcal H}(z,t)=0.450\,e^{-11.76z}\cos\left(3.14\cdot10^{9}t-33.57z-0.337\right)\hat y\ \ \text{A/m}$$
הספק ב-$z=0$:
$$\vec S_{avg}=\frac{|E_0|^2}{2|\eta_c|}\cos\theta_\eta\,\hat z=\frac{2500}{2\cdot111.0}\cdot\cos(19.3^\circ)\,\hat z=11.26\cdot0.944\,\hat z=10.6\ \hat z\ \ \text{W/m}^2$$

### 🔎 בדיקת שפיות
- $\alpha<\beta$ – נכון לכל תווך שאינו מוליך טוב (במוליך טוב $\alpha=\beta$).
- $\theta_\eta=19.3^\circ$ – בין $0^\circ$ (חסר הפסדים) ל-$45^\circ$ (מוליך טוב), כמו שצריך לתווך כללי.
- $|\eta_c|<\eta$ – הפסדים תמיד מקטינים את גודל העכבה.
- אימות ישיר: $\gamma=\sqrt{j\omega\mu(\sigma+j\omega\varepsilon)}=11.76+j33.57$ – זהה.

## ✍️ כך כותבים את זה במחברת
1. $\omega$, $\omega\varepsilon$, $\tan\delta=0.8$ ← "תווך כללי, אין קירוב".
2. $\alpha=11.76$, $\beta=33.57$, $\lambda=18.7$ cm, $v_p=9.36\cdot10^7$.
3. $\vec{\mathcal E}$ עם $e^{-\alpha z}$, משרעת $15.4$ V/m, $102$ dB/m.
4. $\delta_s=8.5$ cm, $39.2$ cm ל-1%.
5. $\eta_c=111\angle19.3^\circ$, $\vec{\mathcal H}$ בכיוון $\hat y$ עם $-0.337$ בפאזה, $S_{avg}=10.6$ W/m².

## ⚠️ טעויות נפוצות
- להשתמש בקירוב "דל הפסדים" ($\alpha\approx\frac\sigma2\sqrt{\mu/\varepsilon}=0.1\cdot125.6=12.6$, $\beta\approx31.4$, $\eta\approx125.6$ ממשי) – $\alpha$ יוצא גבוה ב-7%, $\beta$ נמוך ב-6%, ומאבדים את הזווית $19.3^\circ$ של $\eta_c$. כש-$x\approx0.8$ חייבים את הנוסחאות המלאות.
- לשכוח את $-\theta_\eta$ בפאזה של $\vec{\mathcal H}$, או לשים אותו ב-$\vec{\mathcal E}$.
- לשכוח $\cos\theta_\eta$ בהספק בתווך מפסיד.
"""))

# ---------------------------------------------------------------- Q2
Q.append(dict(
    title="🎯 מבחן תרגול 1 · שאלה 2 (30 נק') · קיטוב מעגלי ופגיעה ניצבת",
    topic="פגיעה ניצבת וקיטוב",
    question_md=HEAD + r"""### שאלה 2 (30 נקודות)
> 📌 תאום של הקיטוב המעגלי מהרצאה 3 (שקף RHCP: $E_0(\hat x-j\hat y)e^{-jk_0z}$) ושל הפגיעה הניצבת מהרצאות 3–4.

באזור $z<0$ אוויר. באזור $z>0$ דיאלקטרי חסר הפסדים עם $\varepsilon_r=4$, $\mu_r=1$.
מהאוויר פוגע בניצב לממשק ($z=0$) גל בתדר $f=1\ \text{GHz}$:
$$\tilde E_i=10\left(\hat x-j\hat y\right)e^{-jk_0z}\ \ \text{V/m}$$

**א.** רשמו את $\vec{\mathcal E}_i(z,t)$ וקבעו את סוג הקיטוב וכיוון הסיבוב (RHCP / LHCP). נמקו.

**ב.** חשבו את $k_0$, $\lambda_0$, ובתווך 2: $k_2$, $\lambda_2$, $v_{p2}$ ו-$\eta_2$.

**ג.** חשבו את מקדם ההחזרה $\Gamma$ ומקדם המעבר $T$, ורשמו את הפאזורים של הגל המוחזר $\tilde E_r$ ושל הגל העובר $\tilde E_t$.

**ד.** קבעו את סוג הקיטוב וכיוון הסיבוב של הגל המוחזר ושל הגל העובר. נמקו.

**ה.** חשבו את צפיפויות ההספק הממוצעות של הגל הפוגע, המוחזר והעובר, הראו שמתקיים שימור הספק, ומצאו את ה-SWR באוויר ואת המיקום הקרוב ביותר לממשק שבו משרעת השדה (בכל רכיב) מקסימלית.

""" + ALT + NOTE,
    solution_md=r"""💡 רמז 1: $-j=e^{-j\pi/2}$, כלומר רכיב $y$ מפגר ב-$90^\circ$: $\mathcal E_y=10\cos(\omega t-k_0z-\frac\pi2)=10\sin(\omega t-k_0z)$. לבדוק לאן השדה מסתובב ב-$z=0$ מ-$t=0$ ל-$t=T/4$.

💡 רמז 2: $\Gamma$ ו-$T$ לא תלויים בקיטוב – אותו $\Gamma$ לכל רכיב (פגיעה ניצבת).

💡 רמז 3: הגל המוחזר מתקדם ב-$-\hat z$. אותה תבנית $(\hat x-j\hat y)$ עם כיוון התקדמות הפוך = כיוון סיבוב **הפוך**.

## 📄 הנוסחאות שצריך (דף הנוסחאות של הקורס, סעיפים 5, 7, 8)
- נוסחה 1 – $k=\omega\sqrt{\mu\varepsilon}=\frac{\omega\sqrt{\varepsilon_r}}{c}$, $\lambda=\frac{2\pi}k$, $\eta=\frac{\eta_0}{\sqrt{\varepsilon_r}}$ (סעיף 5)
- נוסחה 2 – קיטוב: $\Delta\phi=\phi_y-\phi_x$; מעגלי אם $E_{0x}=E_{0y}$ ו-$\Delta\phi=\pm\frac\pi2$; לגל ב-$+z$: $-\frac\pi2$ = RHCP, $+\frac\pi2$ = LHCP; לגל ב-$-z$ – הפוך (סעיף 7)
- נוסחה 3 – $\Gamma=\dfrac{\eta_2-\eta_1}{\eta_2+\eta_1}$, $T=1+\Gamma$ (סעיף 8)
- נוסחה 4 – $\tilde E_r=\Gamma E_0e^{+jk_1z}$, $\tilde E_t=TE_0e^{-jk_2z}$ (סעיף 8)
- נוסחה 5 – $S_{avg}=\frac{|E|^2}{2\eta}$; חלק מוחזר $|\Gamma|^2$; $\text{SWR}=\frac{1+|\Gamma|}{1-|\Gamma|}$ (סעיפים 6, 8, 12)

## 🧭 התוכנית
מעבר לזמן ← קיטוב ← קבועי הגל בשני התווכים ← $\Gamma,T$ ← שדות מוחזר ועובר ← הקיטוב שלהם ← הספקים ו-SWR.

## סעיף א – הגל הפוגע בזמן וקיטובו
$$\vec{\mathcal E}_i=\text{Re}\{\tilde E_ie^{j\omega t}\}=10\cos(\omega t-k_0z)\,\hat x+10\cos\left(\omega t-k_0z-\tfrac\pi2\right)\hat y=10\cos(\omega t-k_0z)\,\hat x+10\sin(\omega t-k_0z)\,\hat y$$
- משרעות שוות ($10=10$) ו-$\Delta\phi=\phi_y-\phi_x=-\frac\pi2$ ← **קיטוב מעגלי**.
- ב-$z=0$: ב-$t=0$ השדה $10\hat x$; ב-$\omega t=\frac\pi2$ השדה $10\hat y$ ← מסתובב מ-$\hat x$ ל-$\hat y$.
- כלל יד ימין: אגודל בכיוון ההתקדמות $+\hat z$, האצבעות מ-$\hat x$ ל-$\hat y$ ← **RHCP** (בדיוק הצורה $E_0(\hat x-j\hat y)e^{-jk_0z}$ מהרצאה 3).

## סעיף ב – קבועי הגל
$$k_0=\frac{\omega}{c}=\frac{2\pi\cdot10^9}{3\cdot10^8}=20.94\ \text{rad/m},\qquad \lambda_0=\frac cf=30\ \text{cm}$$
$$k_2=k_0\sqrt{\varepsilon_r}=41.89\ \text{rad/m},\quad \lambda_2=\frac{\lambda_0}{2}=15\ \text{cm},\quad v_{p2}=\frac c2=1.5\cdot10^{8}\ \text{m/s},\quad \eta_2=\frac{\eta_0}{2}=188.4\ \Omega$$

## סעיף ג – $\Gamma$, $T$ והשדות
$$\Gamma=\frac{\eta_2-\eta_0}{\eta_2+\eta_0}=\frac{\eta_0/2-\eta_0}{\eta_0/2+\eta_0}=\frac{-1/2}{3/2}=-\frac13,\qquad T=1+\Gamma=\frac23$$
$$\tilde E_r=-\frac{10}{3}\left(\hat x-j\hat y\right)e^{+jk_0z}\ \ \text{V/m}\qquad(z<0)$$
$$\tilde E_t=\frac{20}{3}\left(\hat x-j\hat y\right)e^{-jk_2z}\ \ \text{V/m}\qquad(z>0)$$
בדיקת רציפות ב-$z=0$: $\tilde E_i+\tilde E_r=(10-\frac{10}3)(\hat x-j\hat y)=\frac{20}3(\hat x-j\hat y)=\tilde E_t$ ✔.

## סעיף ד – הקיטוב של הגלים המוחזר והעובר
- **עובר:** אותה תבנית $(\hat x-j\hat y)$, מתקדם ב-$+\hat z$, משרעות שוות ← **RHCP** (משרעת $6.67$ V/m).
- **מוחזר:** בזמן, ב-$z=0$: $\vec{\mathcal E}_r=-\frac{10}3\left[\cos\omega t\,\hat x+\sin\omega t\,\hat y\right]$. גם הוא מסתובב מ-$\hat x$ ל-$\hat y$, אבל מתקדם ב-$-\hat z$. אגודל ב-$-\hat z$ עם סיבוב $\hat x\to\hat y$ ← יד **שמאל** ← **LHCP**.
> ⭐ זו נקודה קלאסית למבחן: החזרה מממשק מהפכת את כיוון הסיבוב של קיטוב מעגלי (ה-$-\frac13$ רק מוסיף $180^\circ$ לשני הרכיבים יחד ולא משנה את הקיטוב).

## סעיף ה – הספקים, SWR ומיקום המקסימום
$|\tilde E_i|^2=10^2+10^2=200$ (שני הרכיבים).
$$S_i=\frac{200}{2\eta_0}=\frac{200}{753.5}=0.2654\ \text{W/m}^2$$
$$S_r=|\Gamma|^2S_i=\frac19\cdot0.2654=0.0295\ \text{W/m}^2\quad(11.1\%)$$
$$S_t=\frac{|T|^2\cdot200}{2\eta_2}=\frac{\frac49\cdot200}{376.7}=0.2359\ \text{W/m}^2\quad(88.9\%)$$
שימור: $0.0295+0.2359=0.2654=S_i$ ✔.

$$\text{SWR}=\frac{1+|\Gamma|}{1-|\Gamma|}=\frac{1+\frac13}{1-\frac13}=2$$
המשרעת של כל רכיב באוויר: $|E_x(z)|=10\left|1+\Gamma e^{j2k_0z}\right|$. כיוון ש-$\Gamma<0$, ב-$z=0$ מתקבל **מינימום** ($10\cdot\frac23=6.67$ V/m). המקסימום הקרוב במרחק $\frac{\lambda_0}{4}$:
$$z_{max}=-\frac{\lambda_0}4=-7.5\ \text{cm},\qquad |E|_{max}=10\cdot\frac43=13.3\ \text{V/m}$$

### 🔎 בדיקת שפיות
- $\eta_2<\eta_1$ ← $\Gamma<0$ ← מינימום על הממשק (כמו קיר מוליך, רק חלש יותר).
- $\text{SWR}=\frac{13.3}{6.67}=2$ ✔.
- $S_r+S_t=S_i$ ✔.

## ✍️ כך כותבים את זה במחברת
1. מעבר לזמן, $\Delta\phi=-\frac\pi2$, סיבוב $\hat x\to\hat y$, RHCP.
2. $k_0,\lambda_0,k_2,\lambda_2,v_{p2},\eta_2$.
3. $\Gamma=-\frac13$, $T=\frac23$, $\tilde E_r$, $\tilde E_t$ + בדיקת רציפות.
4. עובר RHCP; מוחזר LHCP (התקדמות הפוכה).
5. $S_i,S_r,S_t$ + שימור; SWR $=2$; מקסימום ב-$-7.5$ cm.
"""))

# ---------------------------------------------------------------- Q3
Q.append(dict(
    title="🎯 מבחן תרגול 1 · שאלה 3 (40 נק') · קו תמסורת, רבע גל וגדם מקבילי",
    topic="קו תמסורת ותיאום",
    question_md=HEAD + r"""### שאלה 3 (40 נקודות)
> 📌 תאום של התרגיל מהרצאה 8 ($Z_0=75$, $Z_L=30-j20$, $l=0.3\lambda$), של תיאום ברבע גל (הרצאה 7, תרגול 8) ושל תיאום בגדם מקבילי (הרצאה 8, תרגול 7).

קו תמסורת חסר הפסדים באוויר, $Z_0=50\ \Omega$, בתדר $f=1\ \text{GHz}$ (כלומר $\lambda=30\ \text{cm}$), מסתיים בעומס
$$Z_L=100+j50\ \Omega$$

**א.** חשבו את מקדם ההחזרה בעומס $\Gamma_L$ (גודל וזווית) ואת ה-SWR.

**ב.** חשבו את עכבת הכניסה במרחק $l=0.15\lambda$ ($4.5\ \text{cm}$) מהעומס. בדקו את התוצאה דרך $\Gamma_{in}$.

**ג.** מצאו את המרחקים מהעומס למקסימום המתח הראשון $d_{max}$ ולמינימום המתח הראשון $d_{min}$ (ב-$\lambda$ וב-cm), ואת העכבה בכל אחת מהנקודות.

**ד.** תכננו תיאום בשנאי רבע גל: היכן מחברים אותו, מה עכבתו האופיינית $Z_t$ ומה אורכו? תנו את שתי האפשרויות.

**ה.** תכננו תיאום בגדם מקבילי מקוצר (short-circuited shunt stub) בעל $Z_0=50\ \Omega$: מצאו את המרחק $d$ מהעומס ואת אורך הגדם $l_s$ – לשני הפתרונות.

""" + ALT3 + NOTE,
    solution_md=r"""💡 רמז 1: לנרמל: $z_L=\frac{Z_L}{Z_0}=2+j1$. $\Gamma_L=\frac{z_L-1}{z_L+1}$ – להכפיל בצמוד של המכנה.

💡 רמז 2: $d_{max}$: הנקודה שבה הזווית של $\Gamma(d)=\Gamma_Le^{-j2\beta d}$ מתאפסת ← $d_{max}=\frac{\theta_\Gamma}{4\pi}\lambda$; $d_{min}=d_{max}+\frac\lambda4$. שם העכבה ממשית – שם מחברים שנאי רבע גל.

💡 רמז 3: לגדם מקבילי עובדים באדמיטנס: $y_L=\frac1{z_L}=0.4-j0.2$. מחפשים $d$ שבו $\text{Re}\{y(d)\}=1$, ואז הגדם מבטל את $\text{Im}$. לגדם מקוצר: $y_s=-j\cot\beta l_s$.

## 📄 הנוסחאות שצריך (דף הנוסחאות של הקורס, סעיפים 12 ו-14)
- נוסחה 1 – $\Gamma_L=\dfrac{Z_L-Z_0}{Z_L+Z_0}$, $\ \text{SWR}=\dfrac{1+|\Gamma_L|}{1-|\Gamma_L|}$
- נוסחה 2 – $Z_{in}=Z_0\dfrac{Z_L+jZ_0\tan\beta l}{Z_0+jZ_L\tan\beta l}$, $\ \Gamma_{in}=\Gamma_Le^{-j2\beta l}$
- נוסחה 3 – בנקודות הקיצון: $Z_{max}=Z_0\cdot\text{SWR}$, $Z_{min}=\dfrac{Z_0}{\text{SWR}}$
- נוסחה 4 – שנאי רבע גל: $Z_t=\sqrt{Z_0R}$, אורך $\frac\lambda4$
- נוסחה 5 – $y_{in}=\dfrac{y_L+j\tan\beta d}{1+jy_L\tan\beta d}$; גדם מקוצר $y_s=-j\cot\beta l_s$, גדם פתוח $y_s=+j\tan\beta l_s$
- נוסחה 6 (נוחה במבחן, Pozar) – לגדם מקבילי: $t=\tan\beta d=\dfrac{X_L\pm\sqrt{R_L\left[(Z_0-R_L)^2+X_L^2\right]/Z_0}}{R_L-Z_0}$

## 🧭 התוכנית
$z_L$ ← $\Gamma_L$, SWR ← $Z_{in}$ (נוסחה + בדיקה ב-$\Gamma$) ← $d_{max},d_{min}$ ← רבע גל ← אדמיטנס ← $d$ ← הגדם. הכול אפשר גם על דיאגרמת סמית – החישוב פה מדויק והדיאגרמה לבדיקה.

## סעיף א – $\Gamma_L$ ו-SWR
$$z_L=\frac{100+j50}{50}=2+j1$$
$$\Gamma_L=\frac{z_L-1}{z_L+1}=\frac{1+j}{3+j}=\frac{(1+j)(3-j)}{(3+j)(3-j)}=\frac{3-j+3j+1}{10}=0.4+j0.2$$
$$|\Gamma_L|=\sqrt{0.16+0.04}=0.447,\qquad \theta_\Gamma=\arctan\frac{0.2}{0.4}=26.57^\circ$$
$$\text{SWR}=\frac{1+0.447}{1-0.447}=\frac{1.447}{0.553}=2.62$$

## סעיף ב – $Z_{in}$ ב-$0.15\lambda$
$$\beta l=\frac{2\pi}{\lambda}\cdot0.15\lambda=0.3\pi=54^\circ,\qquad \tan54^\circ=1.376$$
$$Z_{in}=50\cdot\frac{(100+j50)+j50\cdot1.376}{50+j(100+j50)\cdot1.376}=50\cdot\frac{100+j118.8}{50-68.8+j137.6}=50\cdot\frac{100+j118.8}{-18.8+j137.6}$$
$$Z_{in}=37.5-j41.5\ \Omega$$
**בדיקה דרך $\Gamma$:** $2\beta l=108^\circ$ ← $\Gamma_{in}=0.447\angle(26.57^\circ-108^\circ)=0.447\angle-81.4^\circ=0.067-j0.442$
$$z_{in}=\frac{1+\Gamma_{in}}{1-\Gamma_{in}}=\frac{1.067-j0.442}{0.933+j0.442}=0.75-j0.83\ \Rightarrow\ Z_{in}=37.5-j41.5\ \Omega\ \checkmark$$
(על סמית: מסתובבים $0.15\lambda$ עם כיוון השעון ("לכיוון המחולל") על מעגל SWR $=2.62$.)

## סעיף ג – $d_{max}$ ו-$d_{min}$
מקסימום מתח כאשר $\theta_\Gamma-2\beta d=0$:
$$d_{max}=\frac{\theta_\Gamma}{4\pi}\lambda=\frac{26.57^\circ}{720^\circ}\lambda=0.0369\lambda=1.11\ \text{cm}$$
$$d_{min}=d_{max}+\frac\lambda4=0.2869\lambda=8.61\ \text{cm}$$
$$Z(d_{max})=Z_0\cdot\text{SWR}=50\cdot2.618=130.9\ \Omega,\qquad Z(d_{min})=\frac{Z_0}{\text{SWR}}=\frac{50}{2.618}=19.1\ \Omega$$
(שתיהן ממשיות טהורות – נקודות החיתוך של מעגל ה-SWR עם הציר הממשי בסמית.)

## סעיף ד – שנאי רבע גל
- **אפשרות 1 – ב-$d_{max}=1.11$ cm:** $Z_t=\sqrt{50\cdot130.9}=80.9\ \Omega$.
- **אפשרות 2 – ב-$d_{min}=8.61$ cm:** $Z_t=\sqrt{50\cdot19.1}=30.9\ \Omega$.

אורך השנאי בשני המקרים: $\frac\lambda4=7.5\ \text{cm}$ (קו אוויר). את השנאי מכניסים בנקודה שבה העכבה ממשית, כי שנאי רבע גל מתאם רק עומס ממשי.

## סעיף ה – גדם מקבילי מקוצר
$R_L=100$, $X_L=50$, $Z_0=50$:
$$t=\frac{50\pm\sqrt{100\left[(50-100)^2+50^2\right]/50}}{100-50}=\frac{50\pm\sqrt{10000}}{50}=\frac{50\pm100}{50}\ \Rightarrow\ t_1=3,\ t_2=-1$$
**פתרון 1:** $\beta d_1=\arctan3=71.57^\circ$ ← $d_1=\frac{71.57^\circ}{360^\circ}\lambda=0.1988\lambda=5.96\ \text{cm}$.
שם (הצבה בנוסחה 5 עם $y_L=0.4-j0.2$, $t=3$):
$$y(d_1)=\frac{0.4-j0.2+j3}{1+j(0.4-j0.2)\cdot3}=\frac{0.4+j2.8}{1.6+j1.2}=1+j1$$
הגדם צריך לתת $-j1$: $-j\cot\beta l_s=-j1\Rightarrow\cot\beta l_s=1\Rightarrow\beta l_s=45^\circ$ ← $l_s=\frac\lambda8=3.75\ \text{cm}$.

**פתרון 2:** $t=-1$ ← $\beta d_2=180^\circ-45^\circ=135^\circ$ ← $d_2=0.375\lambda=11.25\ \text{cm}$.
$$y(d_2)=\frac{0.4-j0.2-j1}{1-j(0.4-j0.2)}=\frac{0.4-j1.2}{0.8-j0.4}=1-j1$$
הגדם צריך לתת $+j1$: $\cot\beta l_s=-1\Rightarrow\beta l_s=135^\circ$ ← $l_s=\frac{3\lambda}8=11.25\ \text{cm}$.

> ⭐ בדרך כלל בוחרים את הפתרון הקצר יותר (פתרון 1: $d=5.96$, $l_s=3.75$ cm) – פחות רגיש לשינוי תדר.

### 🔎 בדיקת שפיות
- $|\Gamma_{in}|=|\Gamma_L|$ בקו חסר הפסדים ✔ (רק הזווית זזה).
- $Z_{max}\cdot Z_{min}=130.9\cdot19.1=2500=Z_0^2$ ✔.
- $d_{min}-d_{max}=\frac\lambda4$ ✔.
- ב-$d_1$ ו-$d_2$ יצא $\text{Re}\{y\}=1$ בדיוק, והחלקים המדומים הפוכים ($\pm j1$) ✔.

## ✍️ כך כותבים את זה במחברת
1. $z_L=2+j1$, $\Gamma_L=0.447\angle26.6^\circ$, SWR $=2.62$.
2. $\beta l=54^\circ$, $Z_{in}=37.5-j41.5\ \Omega$ + בדיקה ב-$\Gamma_{in}=0.447\angle-81.4^\circ$.
3. $d_{max}=0.0369\lambda$, $d_{min}=0.2869\lambda$, $130.9\ \Omega$ / $19.1\ \Omega$.
4. $Z_t=80.9\ \Omega$ ב-$1.11$ cm או $30.9\ \Omega$ ב-$8.61$ cm, אורך $7.5$ cm.
5. $y_L=0.4-j0.2$, $t=3$ או $-1$, $d=5.96$ cm + $l_s=3.75$ cm, או $d=11.25$ cm + $l_s=11.25$ cm.
"""))

out = Path(__file__).resolve().parents[1] / "waves_mock1_1312.json"
out.write_text(json.dumps([dict(ord=900 + k, **q) for k, q in enumerate(Q)], ensure_ascii=False, indent=1), encoding="utf-8")
print(out, len(Q))
