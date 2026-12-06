# Bank – levels 1-2, lectures 1-6. "## EX <id> | level | T<n>" = an existing exercise; "## NEW <lecture|practice><N> | level | T<n> | title" = a new one.

## NEW lecture1 | 1 | T7 | η ומהירות בתווך דיאלקטרי
### שאלה
גל מישורי בתדר $f=100$ MHz מתקדם בתווך חסר הפסדים עם $\varepsilon_r=9$ ו-$\mu_r=1$. מצאו את מהירות הפאזה $v_p$, את אורך הגל $\lambda$ ואת העכבה האופיינית $\eta$.
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $f$ | $10^8$ | Hz |
| $\varepsilon_r$ | 9 | – |
| $\mu_r$ | 1 | – |
### רמז 1
כל הגדלים של גל בתווך חסר הפסדים יוצאים מ-$\varepsilon_r$ ו-$\mu_r$ דרך השורש $\sqrt{\mu_r\varepsilon_r}$.
### רמז 2
$v_p=\frac{c}{\sqrt{\mu_r\varepsilon_r}}$ ו-$\eta=\eta_0\sqrt{\frac{\mu_r}{\varepsilon_r}}$.
### רמז 3
$\sqrt{9}=3$: המהירות קטנה פי 3, וגם העכבה קטנה פי 3. ואז $\lambda=\frac{v_p}{f}$.
### פתרון
**למה:** בתווך חסר הפסדים הגל איטי פי $\sqrt{\mu_r\varepsilon_r}$ מאשר בריק.

**נוסחה:**
$$
v_p=\frac{c}{\sqrt{\mu_r\varepsilon_r}}
$$
**הצבה:**
$$
v_p=\frac{3\cdot10^8\ \text{m/s}}{\sqrt{9}}
$$
**תוצאה:** ✅ $v_p=10^8$ m/s

**נוסחה:**
$$
\lambda=\frac{v_p}{f}
$$
**הצבה:**
$$
\lambda=\frac{10^8\ \text{m/s}}{10^8\ \text{Hz}}
$$
**תוצאה:** ✅ $\lambda=1$ m

**נוסחה:**
$$
\eta=\eta_0\sqrt{\frac{\mu_r}{\varepsilon_r}}
$$
**הצבה:**
$$
\eta=377\,\Omega\cdot\sqrt{\frac19}=\frac{377}{3}\,\Omega
$$
**תוצאה:** ✅ $\eta\approx125.7\,\Omega$
### בדיקה
$v_p<c$ ✓, $\eta<377\,\Omega$ ✓ (חומר לא מגנטי מוריד את העכבה). באוויר $\lambda_0=3$ m, ובחומר קטן פי 3 – 1 m ✓.

## NEW lecture1 | 1 | T1 | מעבר מזמן לפאזור
### שאלה
נתון השדה $\vec{\mathcal E}(z,t)=\hat y\,5\sin(2\pi\cdot10^8t-2z)$ V/m. כתבו את הפאזור $\tilde E(z)$, וקבעו לאיזה כיוון הגל מתקדם.
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| משרעת | 5 | V/m |
| $\omega$ | $2\pi\cdot10^8$ | rad/s |
| $\beta$ | 2 | rad/m |
| כיוון השדה | $\hat y$ | – |
### רמז 1
פאזור מוגדר ביחס ל-$\cos$, לא ל-$\sin$.
### רמז 2
$\sin x=\cos\left(x-\frac{\pi}{2}\right)$, ו-$e^{-j\pi/2}=-j$.
### רמז 3
$5\cos\left(\omega t-2z-\frac{\pi}{2}\right)\ \to\ 5e^{-j\pi/2}e^{-j2z}$. הסימן של $2z$ (מינוס עם $\omega t$ חיובי) קובע את הכיוון.
### פתרון
**למה:** הפאזור הוא המשרעת והפאזה של ה-$\cos$, בלי $e^{j\omega t}$.

**נוסחה:**
$$
\sin x=\cos\left(x-\frac{\pi}{2}\right),\qquad A\cos(\omega t-\beta z+\varphi)\to A\,e^{j\varphi}e^{-j\beta z}
$$
**הצבה:**
$$
5\sin(\omega t-2z)=5\cos\left(\omega t-2z-\frac{\pi}{2}\right)\ \to\ 5\,e^{-j\pi/2}e^{-j2z}
$$
**תוצאה:** ✅
$$
\tilde E(z)=-j5\,e^{-j2z}\,\hat y\ \ \text{V/m}
$$
הגל מתקדם ל-$+\hat z$ ($\omega t$ ו-$\beta z$ בסימנים הפוכים).
### בדיקה
חזרה לזמן: $\text{Re}\{-j5e^{-j2z}e^{j\omega t}\}=5\sin(\omega t-2z)$ ✓ (כי $\text{Re}\{-je^{jx}\}=\sin x$).

## EX b56401e0 | 2 | T2
### נתונים
| נתון | ערך |
|---|---|
| $\vec A$ | $(1,\ 2,\ -3)$ |
| $\vec B$ | $(0,\ -4,\ 1)$ |
| $\vec C$ | $(2,\ -3,\ 4)$ |
### רמז 1
שני הסעיפים מתחילים מאותו כלי: מכפלה סקלרית.
### רמז 2
$\cos\varphi=\frac{\vec A\cdot\vec B}{|\vec A||\vec B|}$, וההיטל הווקטורי הוא $\frac{\vec A\cdot\vec C}{|\vec C|^2}\vec C$.
### רמז 3
$\vec A\cdot\vec B=-11$, $|\vec A|=\sqrt{14}$, $|\vec B|=\sqrt{17}$. $\vec A\cdot\vec C=-16$, $|\vec C|^2=29$.
### בדיקה
$\vec A\cdot\vec B<0$ ⇐ זווית קהה ($135.5^\circ$) ✓. ההיטל יוצא בכיוון $-\vec C$, כי גם $\vec A\cdot\vec C<0$ ✓.

## EX e170a79a | 2 | T3
### נתונים
| נתון | ערך |
|---|---|
| $\vec E_{in}$ ($r<R$) | $\frac{1}{R}(-\hat r\cos\theta+\hat\theta\sin\theta)$ |
| $\vec E_{out}$ ($r>R$) | $\frac{R^2}{r^3}(2\hat r\cos\theta+\hat\theta\sin\theta)$ |
| תווך | ריק, $\varepsilon_0$ |
### רמז 1
מטען בתוך נפח ⇐ דיברגנץ. מטען על שטח ⇐ קפיצה ברכיב הנורמלי.
### רמז 2
בכדוריות: $\nabla\cdot\vec E=\frac{1}{r^2}\partial_r(r^2E_r)+\frac{1}{r\sin\theta}\partial_\theta(\sin\theta E_\theta)$. על השפה: $\rho_s=\varepsilon_0(E_{out,r}-E_{in,r})|_{r=R}$.
### רמז 3
בפנים שני האיברים של הדיברגנץ הם $\mp\frac{2\cos\theta}{rR}$ ומתבטלים. על השפה $E_{out,r}(R)=\frac{2\cos\theta}{R}$ ו-$E_{in,r}(R)=-\frac{\cos\theta}{R}$. משמר ⇐ שדה סטטי.
### בדיקה
$\rho_s$ ביחידות C/m² ✓. הוא חיובי בחצי העליון ($\cos\theta>0$) ושלילי בתחתון – מטען כולל אפס, כמו שמצפים מדיפול ✓.

## EX 93c7e01d | 2 | T7
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $f$ | 5 | GHz |
| $\lambda$ (בחומר) | 3 | cm |
| $\mu_r$ | 1 | – |
| הפסדים | אין | – |
### רמז 1
$\lambda$ נתון **בתוך** החומר – ממנו יוצאים $k$ ו-$v_p$ ישירות.
### רמז 2
$k=\frac{2\pi}{\lambda}$, $v_p=\lambda f$, ואז $\varepsilon_r=\left(\frac{c}{v_p}\right)^2$.
### רמז 3
$v_p=0.03\cdot5\cdot10^9=1.5\cdot10^8$ m/s – חצי מ-$c$, ולכן $\varepsilon_r=4$ ו-$\eta=\frac{377}{2}$.
### בדיקה
באוויר $\lambda_0=\frac{c}{f}=6$ cm. בחומר 3 cm – קטן פי $\sqrt{\varepsilon_r}=2$ ✓.

## EX 1c7f3f84 | 2 | T4
### נתונים
| נתון | ערך |
|---|---|
| $\vec E(t)$ | $E_0(y\hat x-x\hat y)\cos(\omega t)$ |
| תווך | $\mu,\ \varepsilon$ |
| מבוקש | $\vec H$ ו-$\vec J$ |
### רמז 1
מתחילים מרוטור של $\vec E$ (פאראדיי), ואז אמפר עבור $\vec J$.
### רמז 2
$E_x=E_0y\cos\omega t$, $E_y=-E_0x\cos\omega t$. אין תלות ב-$z$ ⇐ נשאר רק $(\nabla\times\vec E)_z=\partial_xE_y-\partial_yE_x$.
### רמז 3
$\nabla\times\vec E=-2E_0\cos\omega t\,\hat z$ ⇐ $\vec H=\frac{2E_0}{\omega\mu}\sin\omega t\,\hat z$. $\vec H$ אחיד במרחב ⇐ $\nabla\times\vec H=0$ ⇐ $\vec J=-\varepsilon\frac{\partial\vec E}{\partial t}$.
### בדיקה
יחידות: $\frac{E_0}{\omega\mu}$ = $\frac{\text{V/m}}{\text{(1/s)(H/m)}}$ = A/m ✓. $\vec J$ הפוך בדיוק לזרם ההעתקה, ולכן $\nabla\times\vec H=0$ מתקיים ✓.

## EX 2ca1f576 | 2 | T6
### נתונים
| נתון | ערך |
|---|---|
| $\vec E$ | $\hat xE_0\cos(\omega t-\alpha y-\beta z)$ |
| תווך | ריק ($\mu_0,\varepsilon_0$) |
### רמז 1
עוברים לפאזור ומפעילים לפלסיאן – כל גזירה כפולה מוציאה מינוס ריבוע של המקדם.
### רמז 2
$\nabla^2\left(e^{-j(\alpha y+\beta z)}\right)=-(\alpha^2+\beta^2)e^{-j(\alpha y+\beta z)}$.
### רמז 3
הלמהולץ: $-(\alpha^2+\beta^2)+k_0^2=0$, עם $k_0=\omega\sqrt{\mu_0\varepsilon_0}$.
### בדיקה
$\alpha=0$ ⇐ $\beta=k_0$, גל רגיל בכיוון $z$ ✓. וגאוס: $\vec k=(0,\alpha,\beta)$ ניצב ל-$\hat x$ ✓.

## EX 768dc496 | 2 | T5
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $\vec D$ | $6\hat x-2y\hat y+2z\hat z$ | C/m² |
| $\vec H$ | $15x\hat x+10y\hat y-25z\hat z$ | A/m |
| $\sigma,\ \rho_v$ | 0, 0 | – |
| $\mu$ | $10^{-5}$ | H/m |
| $\varepsilon$ | $4\cdot10^{-9}$ | F/m |
### רמז 1
ארבע משוואות, ארבע בדיקות. השדות סטטיים, אז כל נגזרת בזמן היא אפס.
### רמז 2
דיברגנץ: $\nabla\cdot\vec D=\partial_xD_x+\partial_yD_y+\partial_zD_z$. רוטור של שדה שכל רכיב שלו תלוי רק בקואורדינטה "שלו" – מה הוא?
### רמז 3
$\nabla\cdot\vec D=0-2+2=0=\rho_v$ ✓. $\nabla\cdot\vec H=15+10-25=0$ ✓. שני הרוטורים מתאפסים ✓.
### בדיקה
המקדם 15 הוא בדיוק מה שמאפס את $\nabla\cdot\vec H$. מספר אחר היה מפר את גאוס המגנטי ✓.

## EX b075adf5 | 2 | T4
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $\vec E$ | $E_0\cos(3\pi z)\cos(\omega t)\,\hat x$ | V/m |
| $\omega$ | $9\pi\cdot10^9$ | rad/s |
| $\mu$ | $\mu_0$ | – |
### רמז 1
פאראדיי, ואחריו אינטגרל בזמן.
### רמז 2
ל-$E$ יש רק רכיב $x$ שתלוי ב-$z$ ⇐ $\nabla\times\vec E=\partial_zE_x\,\hat y$.
### רמז 3
$\partial_zE_x=-3\pi E_0\sin(3\pi z)\cos\omega t$ ⇐ $\frac{\partial\vec B}{\partial t}=3\pi E_0\sin(3\pi z)\cos\omega t\,\hat y$ ⇐ אינטגרל: $\frac{3\pi E_0}{\omega}\sin(3\pi z)\sin\omega t\,\hat y$.
### בדיקה
$\frac{\omega}{3\pi}=3\cdot10^9$ – זה לא $c$, כי זה גל **עומד** ולא מתקדם. ובאמת $\vec B$ מפוזר ב-$\sin(3\pi z)$ ו-$\vec E$ ב-$\cos(3\pi z)$ – רבע אורך גל ביניהם, כמו בגל עומד ✓.

## EX 51a7311b | 1 | T10
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $\tilde E$ | $E_0e^{-j\beta z}\hat x$ | V/m |
| $\omega$ | $10^9$ | rad/s |
| $\mu$ | $4\pi\cdot10^{-7}$ | H/m |
### רמז 1
$\tilde H$ ניצב גם ל-$\tilde E$ וגם לכיוון ההתקדמות.
### רמז 2
$\tilde H=\frac{1}{\eta}\hat k\times\tilde E$, עם $\hat k=+\hat z$.
### רמז 3
$\hat z\times\hat x=\hat y$, ו-$\frac{1}{\eta}=\frac{\beta}{\omega\mu}$.
### בדיקה
$\hat E\times\hat H=\hat x\times\hat y=\hat z$ = כיוון ההתקדמות ✓.

## NEW lecture2 | 1 | T9 | סיווג אדמה ב-100 kHz ועומק חדירה
### שאלה
אדמה לחה: $\sigma=0.01$ S/m, $\varepsilon_r=4$, $\mu_r=1$. גל בתדר $f=100$ kHz. סווגו את התווך ומצאו את עומק החדירה $\delta$.
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $\sigma$ | 0.01 | S/m |
| $\varepsilon_r$ | 4 | – |
| $\mu_r$ | 1 | – |
| $f$ | $10^5$ | Hz |
### רמז 1
הסיווג תמיד מתחיל ב-$\tan\delta=\frac{\sigma}{\omega\varepsilon}$.
### רמז 2
$\omega\varepsilon=2\pi\cdot10^5\cdot4\cdot8.854\cdot10^{-12}$.
### רמז 3
$\tan\delta\approx449\gg1$ ⇐ מוליך טוב ⇐ $\delta=\frac{1}{\sqrt{\pi f\mu\sigma}}$.
### פתרון
**למה:** הסיווג קובע איזו נוסחה מותר להפעיל.

**נוסחה:**
$$
\tan\delta=\frac{\sigma}{\omega\varepsilon}
$$
**הצבה:**
$$
\omega\varepsilon=2\pi\cdot10^5\cdot4\cdot8.854\cdot10^{-12}\approx2.225\cdot10^{-5}\ \text{S/m},\qquad \tan\delta=\frac{0.01}{2.225\cdot10^{-5}}
$$
**תוצאה:** ✅ $\tan\delta\approx449\gg1$ – מוליך טוב.

**נוסחה:**
$$
\delta=\frac{1}{\sqrt{\pi f\mu\sigma}}
$$
**הצבה:**
$$
\delta=\frac{1}{\sqrt{\pi\cdot10^5\cdot4\pi\cdot10^{-7}\cdot0.01}}=\frac{1}{\sqrt{3.948\cdot10^{-3}}}
$$
**תוצאה:** ✅ $\delta\approx15.9$ m
### בדיקה
$\lambda_0=3$ km באוויר, ו-$\delta$ קטן מאוד ממנו ✓. ככה מגיעים לאותות ב-VLF מתחת לאדמה ולמים – רק בתדרים נמוכים $\delta$ גדול.

## EX 5ff0de73 | 2 | T8
### נתונים
| נתון | ערך |
|---|---|
| $\vec{\mathcal E}$ | $\hat xA_1\cos(\omega t+\phi_1)+\hat yA_2\cos(\omega t+\phi_2)+\hat zA_3\cos(\omega t+\phi_3)$ |
| ממוצע | על מחזור שלם $T=\frac{2\pi}{\omega}$ |
### רמז 1
$|\vec{\mathcal E}|^2$ הוא סכום ריבועי הרכיבים – הרכיבים ניצבים, ואין איברים מעורבים.
### רמז 2
$\cos^2x=\frac{1+\cos2x}{2}$.
### רמז 3
הממוצע של $\cos(2\omega t+2\phi_i)$ על מחזור הוא 0 ⇐ כל רכיב תורם $\frac{A_i^2}{2}$.
### בדיקה
התוצאה לא תלויה ב-$\phi_i$ ✓ – זה מה שמבדיל ממוצע זמני מערך רגעי.

## EX 92421551 | 2 | T9
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $f$ | 1 | GHz |
| $\mu$ | $\mu_0$ | – |
| $\varepsilon$ | $4\varepsilon_0$ | – |
| $\sigma$ | $10^{-2}$ | S/m |
| $E$ ב-$z=0$ | 100, כיוון $\hat y$ | V/m |
### רמז 1
מסווגים קודם: $\tan\delta=\frac{\sigma}{\omega\varepsilon}$.
### רמז 2
$\tan\delta\approx0.045\ll1$ ⇐ מעט הפסדים: $\beta\approx\omega\sqrt{\mu\varepsilon}$, $\alpha\approx\frac{\sigma}{2}\eta$, $\eta\approx\frac{377}{2}$.
### רמז 3
$\alpha\approx0.942$ Np/m, $\beta\approx41.9$ rad/m. משרעת ב-1 m: $100e^{-0.942}$. $\vec H$ בכיוון $\hat k\times\hat y=-\hat x$.
### בדיקה
$e^{-0.942}\approx0.39$ ⇐ כ-39 V/m ✓. $\vec H$ מוכרח להיות ב-$-\hat x$, כי $\hat y\times(-\hat x)=\hat z$ ✓.

## EX 30c4dbdd | 2 | T9
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $f$ | 1 | MHz |
| $\varepsilon_r$ | 8 | – |
| $\mu_r$ | 1 | – |
| $\sigma$ | 40 | S/m |
### רמז 1
סיווג קודם – $\tan\delta$.
### רמז 2
$\omega\varepsilon\approx4.45\cdot10^{-4}$ ⇐ $\tan\delta\approx9\cdot10^4$ ⇐ מוליך טוב.
### רמז 3
$\alpha=\beta=\sqrt{\pi f\mu\sigma}=\sqrt{\pi\cdot10^6\cdot4\pi\cdot10^{-7}\cdot40}\approx12.6$, $\delta=\frac1\alpha$, $\eta=(1+j)\sqrt{\frac{\pi f\mu}{\sigma}}$.
### בדיקה
$\delta\approx8$ cm, הרבה פחות מ-$\lambda_0=300$ m ✓. הזווית של $\eta$ היא $45^\circ$ ✓, ו-$|\eta|\approx0.44\,\Omega$ – הרבה פחות מ-377 ✓.

## EX 19307f4d | 2 | T9
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $f$ | 5 | GHz |
| $\sigma$ | 4 | S/m |
| $\varepsilon_r$ | 81 | – |
| $\mu_r$ | 1 | – |
### רמז 1
אותו מתכון, אבל הפעם $\tan\delta$ לא קיצוני.
### רמז 2
$\tan\delta=\frac{4}{2\pi\cdot5\cdot10^9\cdot81\cdot8.854\cdot10^{-12}}\approx0.18$ ⇐ תווך כללי עם הפסדים: הנוסחה המלאה.
### רמז 3
$\omega\sqrt{\mu\varepsilon}\approx943$ rad/m. $\alpha=943\sqrt{\frac{\sqrt{1+0.18^2}-1}{2}}$, $\beta=943\sqrt{\frac{\sqrt{1+0.18^2}+1}{2}}$.
### בדיקה
חישוב בדיקה עצמאי (עם $c=3\cdot10^8$) נותן $\alpha\approx83.3$ Np/m, $\beta\approx946$ rad/m, $\delta\approx12.0$ mm. הפתרון השמור נותן $83.7$, $943$ ו-$11.9$ mm – הפרש עיגול של פחות מאחוז. בכל מקרה: פחות מ-2 ס"מ, ולכן אין תקשורת לצוללת ב-5 GHz ✓.

## EX 13a31ffe | 1 | T11
### נתונים
| נתון | ערך |
|---|---|
| $\vec E(t)$ ב-$z=0$ | $3\cos(\omega t)\hat x+3\sin(\omega t)\hat y$ |
| כיוון התקדמות | $+\hat z$ |
### רמז 1
להביא את שני הרכיבים ל-$\cos$.
### רמז 2
$3\sin\omega t=3\cos\left(\omega t-\frac{\pi}{2}\right)$ ⇐ משרעות שוות, $\Delta\phi=-\frac{\pi}{2}$.
### רמז 3
ב-$\omega t=0$ השדה ב-$\hat x$, ב-$\omega t=\frac{\pi}{2}$ ב-$\hat y$ ⇐ מסתובב מ-$x$ ל-$y$.
### בדיקה
$|\vec E|^2=9\cos^2+9\sin^2=9$ קבוע ⇐ מעגל ✓.

## EX dab6987d | 1 | T9
### נתונים
| נתון | ערך |
|---|---|
| תדר | $f_2=4f_1$ |
| תווך | מוליך טוב, אותו $\sigma$ ו-$\mu$ |
### רמז 1
במוליך טוב $\delta$ תלוי בתדר דרך שורש.
### רמז 2
$\delta=\frac{1}{\sqrt{\pi f\mu\sigma}}\propto\frac{1}{\sqrt f}$.
### רמז 3
$\frac{\delta_2}{\delta_1}=\sqrt{\frac{f_1}{f_2}}=\sqrt{\frac14}$.
### בדיקה
תדר גבוה ⇐ חדירה רדודה יותר ✓ (אפקט העור).

## EX b0485a58 | 2 | T13
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $\tilde E$ | $(2\hat x+3\hat y+E_{0z}\hat z)e^{-j(2x+y+k_zz)}$ | V/m |
| $\omega$ | $12\cdot10^8$ | rad/s |
| תווך | ריק, ללא הפסדים | – |
### רמז 1
שני נעלמים, שני תנאים: גודל $\vec k$, ו-$\vec k$ ניצב ל-$\vec E_0$.
### רמז 2
$k_x^2+k_y^2+k_z^2=\left(\frac{\omega}{c}\right)^2=16$.
### רמז 3
$4+1+k_z^2=16$ ⇐ $k_z=\sqrt{11}$. אחר כך $2\cdot2+1\cdot3+\sqrt{11}E_{0z}=0$.
### בדיקה
$E_{0z}=-\frac{7}{\sqrt{11}}\approx-2.11$. הצבה: $4+3-7=0$ ✓.

## EX 44ec295a | 2 | T14
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| תווך | ריק | – |
| כיוון התקדמות | $+\hat z$ | – |
| $f$ | 1 | MHz |
| כיוון $\vec E$ | $-\hat x$ | – |
| משרעת | 1.2 | V/m |
| מקסימום | $t=0$, $z=50$ m | – |
### רמז 1
בונים $\cos(\omega t-kz+\phi)$ וקובעים את $\phi$ מנקודת המקסימום.
### רמז 2
$k=\frac{\omega}{c}=\frac{\pi}{150}$ rad/m. במקסימום הפאזה מתאפסת: $0-k\cdot50+\phi=0$.
### רמז 3
$\phi=\frac{\pi}{3}$. $\vec H=\frac{1}{\eta_0}\hat z\times\vec E$, ועם $\vec E$ ב-$-\hat x$ מתקבל $\vec H$ ב-$-\hat y$.
### בדיקה
הצבת $t=0$, $z=50$: $\cos\left(-\frac{\pi}{3}+\frac{\pi}{3}\right)=1$ ✓. $|H|=\frac{1.2}{377}\approx3.2$ mA/m ✓.

## EX a26af07a | 2 | T10
### נתונים
| נתון | ערך |
|---|---|
| $\tilde E$ | $E_0(\hat x+j\rho_0\hat y)e^{-j\beta z}$ |
| $\rho_0$ | קבוע ממשי |
| תווך | ריק |
### רמז 1
קודם $\tilde H$ בפאזור, ורק אחר כך לזמן.
### רמז 2
$\tilde H=\frac{1}{\eta_0}\hat z\times\tilde E$: $\hat z\times\hat x=\hat y$ ו-$\hat z\times\hat y=-\hat x$.
### רמז 3
$\tilde H=\frac{E_0}{\eta_0}(\hat y-j\rho_0\hat x)e^{-j\beta z}$. בזמן: $-j\to\sin$. מעגלי: $|\rho_0|=1$ (משרעות שוות, הפרש $\frac{\pi}{2}$). לינארי: $\rho_0=0$.
### בדיקה
עם $\rho_0=1$: $|\vec h|^2\propto\cos^2+\sin^2$ = קבוע ⇐ מעגלי ✓.

## EX dfd4c2d9 | 2 | T11
### נתונים
| נתון | ערך |
|---|---|
| $\vec E_1$ | $\cos(\omega t+\beta z)\hat x+\sin(\omega t+\beta z)\hat y$ |
### רמז 1
שימו לב: $+\beta z$ – לאן הגל מתקדם?
### רמז 2
$\sin(\cdot)=\cos\left(\cdot-\frac{\pi}{2}\right)$ ⇐ משרעות שוות, הפרש $\frac{\pi}{2}$ ⇐ מעגלי.
### רמז 3
ב-$z=0$: ב-$\omega t=0$ השדה ב-$\hat x$, ב-$\omega t=\frac{\pi}{2}$ ב-$\hat y$. הגל מתקדם ל-$-\hat z$.
### בדיקה
$|\vec E|=1$ בכל רגע ✓. כיוון הסיבוב תמיד נקבע יחד עם כיוון ההתקדמות – כאן $-\hat z$.

## EX 6bcdad8d | 2 | T12
### נתונים
| נתון | ערך |
|---|---|
| $\vec E_3$ | $\cos(\omega t+\beta z)\hat x-2\sin\left(\omega t+\beta z-\frac{\pi}{4}\right)\hat y$ |
### רמז 1
את הרכיב $y$ צריך להפוך ל-$\cos$ **חיובי**.
### רמז 2
$-\sin\alpha=\cos\left(\alpha+\frac{\pi}{2}\right)$ ⇐ $E_y=2\cos\left(\omega t+\beta z+\frac{\pi}{4}\right)$ ⇐ $E_{x0}=1$, $E_{y0}=2$, $\Delta\phi=\frac{\pi}{4}$.
### רמז 3
$\tan2\psi=\frac{2\cdot1\cdot2\cos\frac{\pi}{4}}{1-4}=\frac{2.83}{-3}$.
### בדיקה
$\Delta\phi$ לא $0$ ולא $\pm\frac{\pi}{2}$, והמשרעות שונות ⇐ אליפטי ✓. התוצאה השמורה: $\psi\approx-21.65^\circ$ ($2\psi\approx-43.3^\circ$). כדאי לבדוק גם את הרביע: אם $E_{y0}>E_{x0}$, הציר הארוך קרוב יותר לציר $y$, ולכן הזווית מציר $x$ של הציר הארוך היא $\psi+90^\circ\approx68.35^\circ$.

## EX 1d44efec | 1 | T15 | lecture4
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $n_1$ | 1 | – |
| $\varepsilon_{r2}$ | 4 ($\mu_r=1$) | – |
| $\theta_i$ | 30 | מעלות |
### רמז 1
סנל עובד עם מקדמי שבירה, לא עם $\varepsilon_r$.
### רמז 2
$n_2=\sqrt{\varepsilon_r}=2$.
### רמז 3
$\sin\theta_t=\frac{1\cdot\sin30^\circ}{2}=0.25$.
### בדיקה
$14.5^\circ<30^\circ$ – לתווך צפוף הגל מתקרב לנורמל ✓.

## EX 2e8d9ba3 | 1 | T18
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $Z_0$ (המקור) | 50 | $\Omega$ |
| $Z_L$ | 200 | $\Omega$ |
| אורך הקטע | $\frac{\lambda}{4}$ | – |
### רמז 1
רבע אורך גל "הופך" את העומס.
### רמז 2
$Z_{in}=\frac{Z_t^2}{Z_L}$, ודורשים $Z_{in}=Z_0$.
### רמז 3
$Z_t=\sqrt{50\cdot200}$.
### בדיקה
$100\,\Omega$ בין 50 ל-200 ✓. הצבה: $\frac{100^2}{200}=50$ ✓.

## EX e79b3205 | 2 | T16
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $\eta_1$ | 377 | $\Omega$ |
| $\eta_2$ | 188.5 | $\Omega$ |
| $\theta_i$ | 30 | מעלות |
| $\theta_t$ (נתון בשאלה) | 15 | מעלות |
| קיטוב | מקביל (TM) | – |
### רמז 1
קיטוב מקביל ⇐ הנוסחה עם $\eta_2\cos\theta_t$ ו-$\eta_1\cos\theta_i$.
### רמז 2
$\Gamma_\parallel=\frac{\eta_2\cos\theta_t-\eta_1\cos\theta_i}{\eta_2\cos\theta_t+\eta_1\cos\theta_i}$.
### רמז 3
$\eta_2\cos15^\circ\approx182.1$, $\eta_1\cos30^\circ\approx326.5$.
### בדיקה
$\Gamma_\parallel\approx-0.28$. השוואה: בפגיעה ניצבת היה יוצא $\frac{188.5-377}{188.5+377}=-\frac13\approx-0.33$ – קרוב ✓. (לפי סנל $\theta_t$ האמיתית היא $14.5^\circ$, כמעט אותו דבר.)

## EX fdf477e9 | 2 | T17
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $f$ | 1 | GHz |
| $E_0$ | 10 | V/m |
| $\sigma$ (נחושת) | $5.813\cdot10^7$ | S/m |
| $\eta_0$ | 377 | $\Omega$ |
### רמז 1
נחושת היא מוליך טוב מאוד – כל הנוסחאות של מוליך טוב.
### רמז 2
$\delta=\frac{1}{\sqrt{\pi f\mu\sigma}}$, $\alpha=\beta=\frac1\delta$, $R_s=\frac{1}{\sigma\delta}$, $\eta_c=(1+j)R_s$.
### רמז 3
$\Gamma\approx-1$ ⇐ $|H_t|\approx\frac{2E_0}{\eta_0}\approx0.053$ A/m ⇐ $P=\frac12|H_t|^2R_s$.
### בדיקה
ההספק הפוגע: $\frac{E_0^2}{2\eta_0}\approx0.133$ W/m². הנבלע: $\approx1.16\cdot10^{-5}$ W/m² – פחות מאלפית האחוז ✓. מתכת היא מראה טובה.

## EX c68c49ac | 2 | T16
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $f$ | 1 | GHz |
| תווך 1 | $\mu=2\mu_0$, $\varepsilon=2\varepsilon_0$ | – |
| תווך 2 | $\mu=\mu_0$, $\varepsilon=3\varepsilon_0$ | – |
| כיוון הגל העובר | $0.6\hat x+0.8\hat z$ | – |
| $P_t$ | 100 | W/m² |
| קיטוב | TM | – |
### רמז 1
את $\theta_t$ קוראים ישר מכיוון הגל העובר. ואז סנל – אבל $n_1$ כולל את $\mu_r=2$!
### רמז 2
$n_1=\sqrt{2\cdot2}=2$, $n_2=\sqrt3$, $\eta_1=120\pi$, $\eta_2=\frac{120\pi}{\sqrt3}$. $E_{0t}$ מ-$P_t=\frac{E_{0t}^2}{2\eta_2}$.
### רמז 3
$\theta_i\approx31.3^\circ$, $\Gamma_\parallel\approx-0.298$, $\tau_\parallel\approx0.75$, $E_{0i}=\frac{E_{0t}}{\tau_\parallel}$. השדה המגנטי העובר: משרעת $\frac{E_{0t}}{\eta_2}$, פאזה $\omega t-k_2(0.6x+0.8z)$.
### בדיקה
שימור אנרגיה בניצב לממשק: $P_i\cos\theta_i=\frac{278.4^2}{2\cdot377}\cdot0.854\approx87.8$, ו-$P_r\cos\theta_i+P_t\cos\theta_t\approx9.1\cdot0.854+100\cdot0.8\approx87.8$ ✓.

## EX 8c561610 | 3 | T16
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $f$ | 1 | GHz |
| תווך 1 | $\mu=\mu_0$, $\varepsilon=2\varepsilon_0$ | – |
| תווך 2 | $\mu=\mu_0$, $\varepsilon=3\varepsilon_0$ | – |
| כיוון הגל העובר | $0.6\hat x+0.8\hat z$ | – |
| $P_t$ | 100 | W/m² |
| קיטוב | TM | – |
### רמז 1
אותו תרגיל כמו בתרגול 4, רק שכאן $\mu_1=\mu_0$ – זה התאום.
### רמז 2
$n_1=\sqrt2$, ולכן $\sin\theta_i=\frac{\sqrt3\cdot0.6}{\sqrt2}$.
### רמז 3
$\theta_i\approx47.3^\circ$ – קרוב לזווית ברוסטר ($50.8^\circ$), ולכן $\Gamma_\parallel$ כמעט אפס.
### בדיקה
$\sin\theta_i>\sin\theta_t$, כי עוברים לתווך צפוף יותר ✓. שימור אנרגיה ✓ (בפתרון).

## NEW lecture5 | 1 | T19 | Γ ו-SWR לעומס של 75 Ω
### שאלה
כבל של $Z_0=50\,\Omega$ מחובר לאנטנה ממשית של $Z_L=75\,\Omega$. מצאו את $\Gamma_L$ ואת ה-SWR.
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $Z_0$ | 50 | $\Omega$ |
| $Z_L$ | 75 | $\Omega$ |
### רמז 1
"הפרש חלקי סכום".
### רמז 2
$\Gamma_L=\frac{75-50}{75+50}$.
### רמז 3
$SWR=\frac{1+|\Gamma|}{1-|\Gamma|}$ עם $|\Gamma|=0.2$.
### פתרון
**למה:** אי-התאמה בין העומס לקו יוצרת גל מוחזר.

**נוסחה:**
$$
\Gamma_L=\frac{Z_L-Z_0}{Z_L+Z_0}
$$
**הצבה:**
$$
\Gamma_L=\frac{75\,\Omega-50\,\Omega}{75\,\Omega+50\,\Omega}=\frac{25}{125}
$$
**תוצאה:** ✅ $\Gamma_L=0.2$

**נוסחה:**
$$
SWR=\frac{1+|\Gamma_L|}{1-|\Gamma_L|}
$$
**הצבה:**
$$
SWR=\frac{1.2}{0.8}
$$
**תוצאה:** ✅ $SWR=1.5$
### בדיקה
עומס ממשי: $SWR=\frac{Z_L}{Z_0}=\frac{75}{50}=1.5$ ✓. $\Gamma>0$ כי $Z_L>Z_0$ ✓.

## NEW lecture5 | 1 | T19 | הפסד החזרה וכמה הספק מגיע לעומס
### שאלה
קו של $Z_0=50\,\Omega$ מחובר לעומס $Z_L=150\,\Omega$. מצאו את הפסד ההחזרה $RL$ ב-dB, ואיזה אחוז מההספק הפוגע מגיע לעומס.
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $Z_0$ | 50 | $\Omega$ |
| $Z_L$ | 150 | $\Omega$ |
### רמז 1
קודם $\Gamma$.
### רמז 2
$|\Gamma|=\frac{150-50}{150+50}=0.5$.
### רמז 3
$RL=-20\log|\Gamma|$. חוזר $|\Gamma|^2$, מגיע $1-|\Gamma|^2$.
### פתרון
**למה:** $RL$ מודד כמה חלש הגל המוחזר. $|\Gamma|^2$ הוא החלק של ההספק שחוזר.

**נוסחה:**
$$
\Gamma=\frac{Z_L-Z_0}{Z_L+Z_0}
$$
**הצבה:**
$$
\Gamma=\frac{150\,\Omega-50\,\Omega}{150\,\Omega+50\,\Omega}=\frac{100}{200}
$$
**תוצאה:** $\Gamma=0.5$

**נוסחה:**
$$
RL=-20\log_{10}|\Gamma|
$$
**הצבה:**
$$
RL=-20\log_{10}0.5=20\cdot0.301
$$
**תוצאה:** ✅ $RL\approx6.02$ dB

**נוסחה:**
$$
\frac{P_L}{P_{inc}}=1-|\Gamma|^2
$$
**הצבה:**
$$
1-0.5^2=1-0.25
$$
**תוצאה:** ✅ 75% מההספק מגיע לעומס (25% חוזר).
### בדיקה
$RL$ חיובי ✓. $|\Gamma|=0.5$ ⇐ מחצית מהמתח חוזרת, אבל רק רבע מההספק – כי הספק הולך כמו ריבוע המתח ✓.

## EX 15a49fbb | 2 | T19
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $Z_0$ | 50 | $\Omega$ |
| $Z_L$ | 100 | $\Omega$ |
| אורך (סעיף ג) | $\frac{\lambda}{8}$ ($\beta\ell=45^\circ$) | – |
### רמז 1
סעיפים א-ב: רק $\Gamma$. סעיף ג: לאורך הקו $\Gamma$ רק מסתובב.
### רמז 2
$\Gamma=\frac13$ ⇐ $SWR=2$, $RL=20\log3$, מגיע לעומס $1-\frac19$.
### רמז 3
$2\beta\ell=90^\circ$ ⇐ $\Gamma_{in}=\frac13\angle-90^\circ$. $Z_{in}$ מהנוסחה עם $\tan45^\circ=1$: $50\cdot\frac{100+j50}{50+j100}$.
### בדיקה
$Z_{in}=40-j30\,\Omega$. בדיקה הפוכה: $\left|\frac{Z_{in}-50}{Z_{in}+50}\right|=\frac{\sqrt{1000}}{\sqrt{9000}}=\frac13$ ✓ – הגודל נשמר.

## EX 6ad53112 | 2 | T18
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| מחולל | 50 | $\Omega$ |
| $Z_L$ (אנטנה, ממשית) | 100 | $\Omega$ |
| תדר תכנון | $f_0$ | – |
### רמז 1
עומס ממשי לממשי ⇐ שנאי רבע גל.
### רמז 2
$Z_1=\sqrt{50\cdot100}$, אורך $\frac{\lambda}{4}$ בתדר $f_0$.
### רמז 3
ב-$2f_0$ אותו קטע הוא $\frac{\lambda}{2}$ ⇐ $\tan\beta\ell=0$ ⇐ $Z_{in}=Z_L$.
### בדיקה
$\frac{Z_1^2}{Z_L}=\frac{5000}{100}=50$ ✓. ב-$2f_0$ חוזרים ל-$\Gamma=\frac13$ – התיאום תלוי תדר ✓.

## EX 7f6b2d3f | 2 | T21
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $Z_0$ | 50 | $\Omega$ |
| $Z_{in}$ הרצוי | $+j50$ | $\Omega$ |
### רמז 1
קו מקוצר מציג $jZ_0\tan\beta\ell$, קו פתוח מציג $-jZ_0\cot\beta\ell$.
### רמז 2
$\tan\beta\ell=1$ ⇐ $\beta\ell=45^\circ$ ⇐ $\ell=\frac{\lambda}{8}$.
### רמז 3
פתוח באותו אורך: $\cot45^\circ=1$ ⇐ $-j50$. מקוצר באורך $\frac{\lambda}{4}$: $\tan90^\circ\to\infty$.
### בדיקה
$+j$ ⇐ סליל, $-j$ ⇐ קבל ✓. $\frac{\lambda}{4}$ הופך קצר לנתק ✓.

## EX 0ca73d92 | 2 | T22
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $L$ | 250 | nH/m |
| $C$ | 100 | pF/m |
| $f$ | 1 | GHz |
### רמז 1
בקו ללא הפסדים הכול יוצא מ-$L$ ו-$C$.
### רמז 2
$Z_0=\sqrt{\frac LC}$, $v_p=\frac{1}{\sqrt{LC}}$.
### רמז 3
$LC=2.5\cdot10^{-17}$ ⇐ $\sqrt{LC}=5\cdot10^{-9}$. $\lambda=\frac{v_p}{f}$, רבע גל $=\frac{\lambda}{4}$.
### בדיקה
$v_p=2\cdot10^8$ m/s – שני שלישים מ-$c$ ✓ (כבל עם דיאלקטרי). $Z_0=50\,\Omega$ – ערך סטנדרטי ✓.

## EX 05d72927 | 2 | T23
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $n_1$ (זכוכית) | 1.5 | – |
| $n_2$ (אוויר) | 1 | – |
| $\theta_i$ | 60 | מעלות |
### רמז 1
מתווך צפוף לדליל – בודקים זווית קריטית.
### רמז 2
$\sin\theta_c=\frac{1}{1.5}$ ⇐ $\theta_c\approx41.8^\circ<60^\circ$ ⇐ החזרה גמורה.
### רמז 3
$\sin\theta_t=1.5\sin60^\circ\approx1.299$ ⇐ $\alpha=k_0\sqrt{1.299^2-1}$. עומק $e$: $z=\frac1\alpha$.
### בדיקה
$\frac1\alpha\approx0.19\lambda_0$ – השדה צמוד לממשק ✓. אין הספק ממוצע לאוויר, כי $|\Gamma|=1$ ✓.

## EX 44cada17 | 2 | T24
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $V_S$ | 10 | V (DC, מפסק ב-$t=0$) |
| $R_S$ | 25 | $\Omega$ |
| $Z_0$ | 50 | $\Omega$ |
| $R_L$ | 100 | $\Omega$ |
| זמן מעבר | $\tau$ | – |
### רמז 1
שני מקדמי החזרה, אחד בכל קצה, וגל ראשון ממחלק מתח.
### רמז 2
$\Gamma_S=\frac{25-50}{75}=-\frac13$, $\Gamma_L=\frac{100-50}{150}=\frac13$, $V_1^+=10\cdot\frac{50}{75}$.
### רמז 3
על העומס: $V_1^+(1+\Gamma_L)$ ב-$\tau$, ואז כל הלוך-חזור מכפיל ב-$\Gamma_S\Gamma_L=-\frac19$.
### בדיקה
מצב מתמיד: $10\cdot\frac{100}{125}=8$ V. אחרי 4 החזרות $7.90$ V – מתכנס ל-8 ✓.

## EX ef7780e6 | 2 | T24
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $v_S(t)$ | $\delta(t)$ | – |
| $R_S$ | 50 | $\Omega$ |
| קו 1, 2, 3 | 50, 100, 50 | $\Omega$ |
| זמן מעבר בכל קו | 2 | μs |
| $R_L$ | 50 | $\Omega$ |
### רמז 1
המקור והעומס מתואמים – גל שמגיע אליהם נבלע. רק שני הצמתים מחזירים.
### רמז 2
$V_1^+=\frac12\delta(t)$. מימין לשמאל ומשמאל לימין הסימנים הפוכים: $\Gamma_{12}=+\frac13$, $\Gamma_{21}=-\frac13$, $T=1+\Gamma$.
### רמז 3
בצומת 1-2 סוכמים את הגל הפוגע והמוחזר שמגיעים באותו זמן (לא שוכחים $1+\Gamma$). פולסים מגיעים כל $2\tau$ (הלוך-חזור בקו 2).
### בדיקה
$T_{12}T_{21}=\frac43\cdot\frac23=\frac89=1-\Gamma_{12}^2$ ✓ (שימור הספק בצומת).

## NEW lecture6 | 1 | T25 | נרמול ומקדם החזרה בסמית
### שאלה
עומס $Z_L=50+j50\,\Omega$ על קו של $Z_0=50\,\Omega$. מצאו את $z_L$, את $\Gamma_L$ (גודל וזווית) ואת ה-SWR. באיזה חצי של דיאגרמת סמית הנקודה נמצאת?
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $Z_0$ | 50 | $\Omega$ |
| $Z_L$ | $50+j50$ | $\Omega$ |
### רמז 1
נרמול = חלוקה ב-$Z_0$.
### רמז 2
$z_L=1+j$, $\Gamma=\frac{z_L-1}{z_L+1}=\frac{j}{2+j}$.
### רמז 3
להכפיל בצמוד: $\frac{j(2-j)}{5}=\frac{1+2j}{5}$.
### פתרון
**למה:** הדיאגרמה עובדת עם עכבות מנורמלות.

**נוסחה:**
$$
z_L=\frac{Z_L}{Z_0}
$$
**הצבה:**
$$
z_L=\frac{50+j50\ \Omega}{50\ \Omega}
$$
**תוצאה:** $z_L=1+j1$ – על מעגל $r=1$, בחצי העליון (השראותי).

**נוסחה:**
$$
\Gamma_L=\frac{z_L-1}{z_L+1}
$$
**הצבה:**
$$
\Gamma_L=\frac{j}{2+j}=\frac{j(2-j)}{(2+j)(2-j)}=\frac{1+2j}{5}
$$
**תוצאה:** ✅ $\Gamma_L=0.2+j0.4\approx0.447\angle63.4^\circ$

**נוסחה:**
$$
SWR=\frac{1+|\Gamma|}{1-|\Gamma|}
$$
**הצבה:**
$$
SWR=\frac{1.447}{0.553}
$$
**תוצאה:** ✅ $SWR\approx2.62$
### בדיקה
הזווית בין $0^\circ$ ל-$180^\circ$ ⇐ חצי עליון ✓, מתאים ל-$x=+1$. בדיקה הפוכה: $\frac{1+\Gamma}{1-\Gamma}=\frac{1.2+0.4j}{0.8-0.4j}=1+j$ ✓.

## NEW lecture6 | 1 | T25 | תנועה של λ/8 לכיוון המקור
### שאלה
בעומס מקדם ההחזרה הוא $\Gamma_L=0.5\angle60^\circ$. מה מקדם ההחזרה במרחק $0.125\lambda$ מהעומס לכיוון המקור, ומה ה-SWR?
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $\Gamma_L$ | $0.5\angle60^\circ$ | – |
| $\ell$ | $0.125\lambda$ | – |
### רמז 1
לאורך קו ללא הפסדים רק הזווית משתנה.
### רמז 2
$\Gamma(\ell)=\Gamma_Le^{-j2\beta\ell}$, ו-$2\beta\ell=2\cdot\frac{2\pi}{\lambda}\cdot0.125\lambda$.
### רמז 3
$2\beta\ell=90^\circ$ ⇐ $60^\circ-90^\circ$.
### פתרון
**למה:** הקו מסובב את $\Gamma$ עם כיוון השעון (לכיוון המקור) בזווית כפולה מהאורך החשמלי.

**נוסחה:**
$$
\Gamma(\ell)=\Gamma_Le^{-j2\beta\ell}
$$
**הצבה:**
$$
2\beta\ell=2\cdot\frac{2\pi}{\lambda}\cdot0.125\lambda=\frac{\pi}{2}=90^\circ,\qquad \Gamma(\ell)=0.5\angle(60^\circ-90^\circ)
$$
**תוצאה:** ✅ $\Gamma(\ell)=0.5\angle-30^\circ$

**נוסחה:**
$$
SWR=\frac{1+|\Gamma|}{1-|\Gamma|}
$$
**הצבה:**
$$
SWR=\frac{1.5}{0.5}
$$
**תוצאה:** ✅ $SWR=3$ – בכל מקום על הקו.
### בדיקה
$|\Gamma|$ לא השתנה ✓. מהזווית $-30^\circ$ הנקודה בחצי התחתון (קיבולי): $z=\frac{1+\Gamma}{1-\Gamma}\approx1.95-j1.30$ ✓.

## EX b1363772 | 2 | T25
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $Z_0$ | 100 | $\Omega$ |
| $Z_L$ | $40+j70$ | $\Omega$ |
| $\ell$ | $0.3\lambda$ | – |
### רמז 1
נרמול, ואז $\Gamma_L$ – בדיאגרמה או בחישוב.
### רמז 2
$z_L=0.4+j0.7$ ⇐ $\Gamma_L=0.589\angle104^\circ$. סיבוב: $2\beta\ell=216^\circ$ (או ב-WTG: $0.106\lambda+0.3\lambda=0.406\lambda$).
### רמז 3
$\Gamma_{in}=0.589\angle-112^\circ$ ⇐ $z_{in}=\frac{1+\Gamma_{in}}{1-\Gamma_{in}}$. $SWR=\frac{1.589}{0.411}$, $RL=-20\log0.589$.
### בדיקה
$z_{in}=0.365-j0.611$ – מה שהראה ה-ADS בהרצאה ✓. $|\Gamma|$ זהה בעומס ובכניסה ✓.

## EX c43eaff2 | 2 | T26
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $Z_0$ | 50 | $\Omega$ |
| $Z_L$ | $100+j50$ | $\Omega$ |
| $\ell$ | $0.15\lambda$ | – |
### רמז 1
אדמיטנס = הנקודה שמול העכבה על אותו מעגל SWR.
### רמז 2
$z_L=2+j$ ⇐ $y_L=\frac{1}{2+j}=0.4-j0.2$. בדיאגרמה: $y_L$ ב-$0.214\lambda$ WTG, ומוסיפים $0.15\lambda$.
### רמז 3
אנליטית: $\beta\ell=54^\circ$, $\tan54^\circ\approx1.376$, $y=\frac{y_L+j1.376}{1+jy_L\cdot1.376}$.
### בדיקה
$y\approx0.61+j0.66$ בשתי הדרכים ✓. $y_Lz_L=(0.4-j0.2)(2+j)=1$ ✓.

## EX 724a3e34 | 2 | T27
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $Z_0$ | 50 | $\Omega$ |
| $Z_L$ | $100+j50$ | $\Omega$ |
| כלים | קטע קו של $50\,\Omega$ + שנאי $\frac{\lambda}{4}$ | – |
### רמז 1
קודם מבטלים את החלק המדומה בתנועה על מעגל SWR, ורק אז שנאי רבע גל.
### רמז 2
$\Gamma_L=\frac{50+j50}{150+j50}=0.4+j0.2=0.447\angle26.57^\circ$. מגיעים לציר הממשי כש-$2\beta\ell_1=26.57^\circ$.
### רמז 3
$\beta\ell_1=13.28^\circ$, ושם $R=50\cdot\frac{1.447}{0.553}\approx130.9\,\Omega$ ⇐ $Z_{01}=\sqrt{50\cdot130.9}$.
### בדיקה
$\frac{80.9^2}{130.9}\approx50\,\Omega$ ✓. אפשרות שנייה (עוד $\frac{\lambda}{4}$): $R=19.1\,\Omega$ ושנאי של $30.9\,\Omega$ – גם נכון.

## EX 1e0ed510 | 2 | T28
### נתונים
| נתון | ערך | יחידות |
|---|---|---|
| $Z_0$ | 80 | $\Omega$ |
| $V_{max}$ | 4 | V |
| $V_{min}$ | 2 | V |
| מקסימום ראשון | $\frac{\lambda}{16}$ מהעומס | – |
### רמז 1
מהגרף: יחס המתחים נותן את $|\Gamma|$, ומיקום המקסימום נותן את הזווית.
### רמז 2
$SWR=2$ ⇐ $|\Gamma_L|=\frac13$. במקסימום $\Gamma(d)$ ממשי חיובי: $\theta_\Gamma-2\beta d_{max}=0$.
### רמז 3
$\theta_\Gamma=2\cdot\frac{2\pi}{\lambda}\cdot\frac{\lambda}{16}=\frac{\pi}{4}$ ⇐ $Z_L=80\cdot\frac{1+\frac13e^{j\pi/4}}{1-\frac13e^{j\pi/4}}$.
### בדיקה
$Z_L\approx111+j59\,\Omega$ ✓. חלק מדומה חיובי ⇐ $\theta_\Gamma$ בחצי העליון ✓. (בלוח יצא $\frac{7\pi}{4}$, שהוא $-45^\circ$ – ההסבר בכרטיס של תרגול 6.)

## EX f2b73bca | 2 | T29
### נתונים
| ענף | $Z_0$ [Ω] | אורך [m] | $\lambda$ [m] | עומס [Ω] |
|---|---|---|---|---|
| 1 (מזין) | 70 | 4.57 | 15 | – |
| 2 | 50 | 3.66 | 10.58 | $70+j40$ |
| 3 | 60 | 6.33 | 10.58 | $43.2+j24$ |
### רמז 1
מהקצוות פנימה: כל ענף לבד, אחר כך מקביל, ובסוף הקו המזין.
### רמז 2
$\beta_i\ell_i=2\pi\frac{\ell_i}{\lambda_i}$: ענף 2 – $0.346\lambda$, ענף 3 – $0.598\lambda$ (כמו $0.098\lambda$ אחרי הורדת $\frac{\lambda}{2}$), מזין – $0.305\lambda$.
### רמז 3
$Z_{in,2}\approx24.7+j8.8$, $Z_{in,3}\approx84.0+j33.1$, במקביל $\approx19.1+j7.0$, ואז דרך הקו המזין.
### בדיקה
התוצאה השמורה: $Z_{in}\approx76.0-j102.2\,\Omega$. בדיקה מהירה: $|\Gamma|$ של $19.1+j7.0$ על $70\,\Omega$ הוא כ-$0.58$, ו-$|\Gamma|$ של $76-j102$ על $70\,\Omega$ הוא גם כ-$0.58$ – הקו המזין לא משנה את הגודל ✓.
