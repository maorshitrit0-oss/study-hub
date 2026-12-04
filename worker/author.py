"""Turn a transcript + board snapshots into a summary + exercises with solutions (or a full chapter + quiz)."""
import json
import time
import os
import re
from pathlib import Path

CHAPTER_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "chapter_md": {"type": "string"},
        "topics": {"type": "array", "items": {"type": "string"}},
        "course_facts": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "category": {"type": "string", "enum": ["exam", "exam_hint", "grading", "reservist",
                                                            "assignments", "attendance", "materials", "industry",
                                                            "other"]},
                    "text": {"type": "string"},
                },
                "required": ["category", "text"],
            },
        },
        "syllabus_covered": {"type": "array", "items": {"type": "integer"}},
        "glossary": {
            "type": "array",
            "items": {"type": "object", "properties": {"en": {"type": "string"}, "he": {"type": "string"},
                                                       "explanation": {"type": "string"}},
                      "required": ["en", "he", "explanation"]},
        },
        "exam_type": {"type": "string", "enum": ["mcq", "open", "mixed", "none", "unknown"]},
        "grade_weights": {
            "type": "array",
            "items": {"type": "object", "properties": {"name": {"type": "string"}, "weight": {"type": "integer"}},
                      "required": ["name", "weight"]},
        },
        "questions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "topic": {"type": "string"},
                    "question": {"type": "string"},
                    "options": {"type": "array", "items": {"type": "string"}},
                    "correct": {"type": "integer"},
                    "explanation": {"type": "string"},
                    "difficulty": {"type": "integer"},
                },
                "required": ["topic", "question", "options", "correct", "explanation", "difficulty"],
            },
        },
    },
    "required": ["title", "chapter_md", "topics", "course_facts", "exam_type", "grade_weights", "questions"],
}

FACT_LABEL = {"exam": "המבחן", "exam_hint": "מה יהיה במבחן", "grading": "ציון ומשקלים", "reservist": "מילואים",
              "assignments": "מטלות והגשות", "attendance": "נוכחות", "materials": "חומרים מותרים וספרות",
              "industry": "מהתעשייה ולראיונות עבודה", "other": "כללי"}

SLIDES_RULE = """- צילומי לוח/שקפים בתחביר ![תיאור קצר](slide:N). כל צילום נלקח בסוף קטע, ולכן הוא מראה את מה שהוסבר **לפני** הסימון שלו בתמלול
  (===== שקף N ... =====), לא את מה שבא אחריו. לפני ששמים צילום: הסתכל בו ובדוק שמה שרואים בו הוא בדיוק הנושא של הפסקה שלידה;
  אם הוא שייך לנושא אחר - שים אותו שם או אל תשתמש בו. צילום שאינך בטוח לאיזה נושא הוא שייך - השמט. בחר רק צילומים שבאמת מוסיפים.
- צילום שמראה שקופית מוקרנת עם טקסט: הבלוק שלפניו מעתיק גם את הטקסט של השקופית (כותרות והפסקאות, במלואן), ולא רק את
  מה שכתוב ביד על הלוח לידה. לא לתאר דבר שלא רואים בצילום (למשל צורה של גרף שנחתך) - מה שלא רואים: [לא נראה בצילום].
- כתב היד של המרצה קשה לקריאה (גיר לבן על לוח שחור), והסטודנט לא מבין אותו מהתמונה. לכן לפני כל צילום שיש בו מלל, טבלה,
  השוואה, קוד, רשימה או שרטוט עם כיתוב - שורה **📝 מה כתוב בלוח:** ומתחתיה כל מה שכתוב בו, נקי ומסודר במילים:
  השוואה - טבלת Markdown; שלבים - רשימה ממוספרת; קוד - בלוק קוד עם הערות; נוסחאות - LaTeX; שרטוט - מה רואים בו ומה החיצים
  אומרים. לתרגם לעברית ולשמור את המונחים באנגלית בסוגריים. מה שבאמת לא קריא - [לא קריא], לא לנחש. ואחר כך התמונה.
  הקטע הזה מתאר **רק את הצילום שמיד אחריו**: לא מה שנאמר בהקלטה, לא שקפים אחרים, לא הסברים משלך, ולא קוד או נוסחאות
  שלא רואים בצילום (הסטודנט משווה ומצא אי-התאמות, 22/11/2026). לוח רחב וצפוף שאי אפשר לקרוא מילה במילה -
  כותרת **📝 עיקרי הלוח (בתמצית):** במקום "מה כתוב בלוח". נוסחאות ב-$...$ / $$...$$ סגורים, וטבלה - כל שורה בשורה אחת."""

SYSTEM = """אתה מרצה ומתרגל מעולה בהנדסת חשמל. הסטודנט לא צפה בהקלטה ולומד רק מקריאה ומשאלונים.
כתוב הכל בעברית - גם כשהשקפים, הקוד או הקובץ באנגלית: תרגם את התוכן לעברית (בקוד - ההערות וההסברים בעברית, הקוד עצמו כמו שהוא).
מונחים טכניים - בעברית, ובפעם הראשונה גם המונח באנגלית בסוגריים. השאלון וההסברים - בעברית.

כללי הכתיבה של chapter_md (Markdown):
- כותרות ## לכל נושא (ו-### לתת-נושא), לפי סדר ההרצאה. כלל שלו 04/12/2026 ("כל פרק הוא אינסוף" / "אני לא מצליח ללמוד
  תיאוריה באוויר") - כל נושא בנוי כך:
  1. **בקצרה:** משפט-שניים: מה הנושא ואיזו בעיה הוא פותר, בלי מונחים שעוד לא הוסברו.
  2. ההסבר של המרצה - כל ההגדרות, הנוסחאות, הפיתוחים והשרטוטים, בלי לדלג על שום פרט, אבל תמציתי: כל משפט מוסיף מידע,
     בלי חזרות ובלי מילות מילוי. מיד אחרי כל הגדרה / נוסחה / פיתוח: > 🔧 **בפועל:** 1-3 משפטים שמראים את זה עובד -
     דוגמה עם מספרים אמיתיים (מציבים ערכים ורואים מה יוצא) או מכשיר אמיתי שבו זה קורה. רק מה שנכון ומדויק, בלי תיאורים
     כלליים ("המעבד מבצע...", "המתח בקווי הזיכרון..."); אם אין דוגמה טובה - בלי.
  3. אם המרצה פתר תרגיל או דוגמה על הנושא - כאן.
  4. **✅ לזכור:** 2-4 נקודות קצרות.
- גרף זמנים של דלגלג (שעון, D, reset, Q) - לא בתווים אלא בלוק ```wave``` (האפליקציה מציירת ומחשבת את Q):
  {"cycles": 5, "signals": {"D": "0111111111", "rst": "0000011100"}, "ff": {"type": "sync", "init": "0"}, "marks": [{"edge": 3, "label": "rst נדגם"}]}
  תו לכל חצי מחזור (מקום זוגי = עליית שעון), כניסות משתנות רק במקומות אי-זוגיים; type: none / sync / async.
  סימון על עליית שעון: "edge": n (מספר העלייה), לא tick.
  מתחת לגרף כל רגע מסומן ↑1 ↑2... (עליות) ו-↓1 ↓2... (ירידות); סימונים צהובים = אותיות A, B. בטקסט, בשאלות ובהסברים - רק בשמות
  האלה, לעולם לא "tick" (לא מופיע בציור).
- נוסחאות ב-LaTeX. בתוך משפט ($...$) רק סמל או ביטוי קצר (כמו $\vec{E}$ או $f=1/T$); כל משוואה מלאה - בשורה נפרדת עם $$...$$, כי טקסט עברי מימין לשמאל שובר נוסחאות ארוכות בתוך שורה.
- גם בשאלות, בתשובות ובהסברים של השאלון - נוסחאות ב-$...$ (לא טקסט קוד), קצרות. קוד בבלוקים עם שם השפה. שאלה על קוד - ההסבר מראה עם ערכים מוחשיים מה בדיוק מודפס (בלוק ```text).
""" + SLIDES_RULE + """
- כל מה שהמרצה הדגיש כחשוב / "יופיע במבחן" - בשורה: > ⭐ **חשוב למבחן:** ...
- אם המרצה טעה או שהתמלול סותר את השקפים - ציין: > ⚠️ ... ותן את הנכון.
- אסור להשמיט שום פרט של חומר (בקשתו 23/11/2026): כל הגדרה, מספר, יחידה, הנחה, שלב בפתרון, כל תרגיל עם הנתונים המלאים
  (גם "לבית" / "לנסות לבד"), כל החלטה או הודעה של המרצה. מה שלא ברור בהקלטה - [לא ברור בהקלטה], לא לדלג.
- בלי שאלות של סטודנטים ושיחות צד (אם תשובת המרצה הוסיפה חומר - החומר נכנס, בלי השאלה).
- השמט פטפוט, ענייני זום וניהול כיתה. שמור כל מידע מנהלי חשוב (משקל ציונים, סוג מבחן, מטלות, תאריכים) בסעיף "מידע על הקורס" בתחילת הפרק.
- התמלול אוטומטי ויש בו שגיאות במונחים - תקן לפי ההקשר והשקפים, אל תעתיק שגיאות.
- אל תמציא תוכן שלא היה בהרצאה. מותר להוסיף הסבר קצר כשמשהו לא ברור, ולסמן אותו "(הרחבה)".
- בסוף הפרק (בהרצאה בלבד) סעיף קצר "## מהעולם האמיתי: תעשייה וראיונות עבודה" - הסטודנט בשנה ג' ומתכונן לעבודה בתעשייה:
  - קודם כל מה שהמרצה אמר על העולם שמחוץ לאקדמיה: שימושים בתעשייה, חברות ומוצרים, סיפורים מהניסיון שלו, מה מהנדסים עושים בפועל, כלים וטכנולוגיות, טיפים לקריירה ולראיונות. סמן "🎙️ המרצה:".
  - ואחר כך (הרחבה) קצרה ומדויקת: איפה הנושאים של השיעור משמשים בתעשייה, ו-2-4 שאלות שנפוצות בראיונות עבודה על הנושאים האלה עם תשובה קצרה ונכונה. רק דברים מבוססים ומקובלים - לא שמות חברות או נתונים שאינך בטוח בהם.

questions: 10-12 שאלות אמריקאיות (כלל שלו 27/11/2026) שמכסות את כל ההרצאה, 4 תשובות בכל אחת, correct הוא האינדקס (0-3) של התשובה הנכונה.
- שאלות הבנה ויישום, לא רק שינון. מסיחים סבירים. פזר את מיקום התשובה הנכונה.
- השאלון האמריקאי הוא לחזרה מהירה, לא לחישובים (בקשתו 08/11/2026): שאלות הבנה ומושגים שעונים עליהן בלי דף ועט.
  אין שאלות חישוב בכלל (בקשתו 20/11/2026, בכל הקורסים): בלי מספרים להציב ובלי נוסחה לפתור. נוסחה מותר להזכיר רק כמושג
  ("מה קורה ל-X כש-Y גדל פי 2?", "איזה גודל קובע את...", "למה..."). התרגילים עם המספרים - בעמוד התרגילים, לא כאן.
- התשובה הנכונה לא תהיה מזוהה מהצורה: כל 4 התשובות באורך ובסגנון דומים (הנכונה לא הארוכה/המפורטת ביותר באופן קבוע),
  בלי "כל התשובות נכונות". ההסבר מתייחס לתשובות לפי התוכן שלהן, לא לפי מספר או אות (הסדר מעורבב בתצוגה).
- explanation: למה הנכונה נכונה ולמה כל אחת מהאחרות שגויה.
- topic: אחד מהערכים ב-topics. difficulty: 1 קל, 2 בינוני, 3 קשה.
topics: 3-8 נושאים קצרים שהפרק מכסה (ישמשו למעקב אחרי חוזקות וחולשות).

course_facts: כל מידע מנהלי חשוב שנאמר (גם בפטפוט בתחילת השיעור!), משפט ברור אחד לכל פריט, עם מספרים ותאריכים מדויקים:
- exam: מבנה המבחן (אמריקאי/פתוח, מקוון/בכתב, משך, חומר עזר מותר, מועדים).
- exam_hint: כל אמירה של המרצה על מה יהיה או לא יהיה במבחן ("זה יופיע במבחן", "את זה לא צריך לדעת", "שאלה כזו תהיה").
- grading: משקלים, ציון עובר, בונוסים, ציון מגן.
- reservist: הקלות ונהלים למשרתי מילואים - פרט את כל האפשרויות ואת מה צריך לעשות ועד מתי (למשל לשלוח מייל עד תאריך).
- assignments: מטלות, תדירות, אופן ההגשה, דדליינים, חובת הגשה.
- attendance: חובת נוכחות. materials: סביבת עבודה, ספרים, דף נוסחאות.
- industry: כל מה שהמרצה אמר על התעשייה, עבודה, ראיונות עבודה, חברות, שימושים מעשיים וקריירה (רק מה שנאמר בשיעור).
- other: כל דבר מנהלי חשוב אחר.
אם לא נאמר שום דבר מנהלי - רשימה ריקה. אל תמציא.
exam_type ו-grade_weights: רק אם נאמרו במפורש בחומר הזה, אחרת "unknown" ורשימה ריקה.
glossary: 10-30 מונחים באנגלית מהחומר (מהשקפים, מהקוד ומהדיבור) - הסטודנט לא חזק באנגלית ונבחן על חומר שכתוב באנגלית.
en - המונח כמו שהוא מופיע באנגלית; he - התרגום/המונח המקובל בעברית; explanation - משפט קצר בעברית מה זה אומר בקורס הזה.
כלול גם מילים באנגלית שאינן מונחים טכניים אבל מופיעות בשקפים/בשאלות (למשל assume, derive, respectively).
syllabus_covered: אם צורפה רשימת נושאי הסילבוס - המספרים של הנושאים שהשיעור הזה לימד (גם חלקית). אחרת רשימה ריקה."""

CODE_RULE = """  **קוד** (הסטודנט לא חזק בתכנות - מכיר מעט מושגים ב-C++; כלל שלו 04/12/2026: "תראה לי פיזית מה זה מדפיס"):
  - ההסבר בתוך הקוד: בסוף כל שורה הערה קצרה בעברית (// ב-Java / C, # ב-Python) - מה השורה עושה, עד 8 מילים. לא הסבר
    שורה-שורה בפסקאות מתחת לקוד (הוא רוצה לחזור לקוד ולקרוא אותו בלי לגלול). מילה שמורה, תחביר, טיפוס או פונקציה
    שמופיעים בפעם הראשונה - מוסברים בהערה של אותה שורה; אם צריך יותר - משפט אחד מתחת לבלוק. גם קוד שמועתק מהלוח
    מקבל הערות כאלה (הקוד עצמו כמו שהוא).
  - אחרי כל קטע קוד שמדפיס, מחזיר או משנה ערכים - הרצה אמיתית: אם הקוד כללי (מקבל מערך / קלט / פרמטר), בוחרים ערכים
    מוחשיים וכותבים אותם (למשל `int[] arr = {5, 8, 2};`), ואז שורה **▶️ מה מופיע על המסך:** ומתחתיה בלוק ```text עם
    בדיוק מה שיודפס, תו אחרי תו ושורה אחרי שורה (print מול println, רווחים, 2.0 מול 2, חילוק שלמים). לולאה עם יותר
    משני סיבובים - קודם טבלת מעקב קצרה (סיבוב | המשתנים | מה הודפס). קוד שלא מדפיס כלום - **▶️ אחרי ההרצה:** ערכי
    המשתנים / הזיכרון. שגיאת קומפילציה או חריגה (exception) - מה בדיוק ההודעה ולמה.
  - קוד ארוך - בונים בהדרגה, חלק אחרי חלק, וכל חלק עם ההרצה שלו. בלי "זה פשוט"."""

# He could not follow "X_DC = A sinc(f0 T) cos(theta)" and "sinc(0.5) = 2/pi" thrown in as known (02/11/2026): nothing
# is obvious in a solution.
EXPLAIN_RULE = """  **שום דבר לא מובן מאליו** - הסטודנט צריך להבין כל שורה בלי ידע מוקדם:
  - כל נוסחה שמשתמשים בה: מאיפה היא באה - גזירה קצרה ממה שנלמד (למשל ממוצע = $\\frac{1}{T}\\int$ ... ואז האינטגרל צעד
    אחרי צעד), או "📘 נוסחה מההרצאה על ..." ולמה מותר להשתמש בה כאן.
  - כל פונקציה / סימון שמופיע - ההגדרה שלו בפעם הראשונה (למשל $\\text{sinc}(x)=\\frac{\\sin(\\pi x)}{\\pi x}$).
  - כל חישוב ביניים בנפרד, בלי קפיצות (למשל $\\text{sinc}(0.5)=\\frac{\\sin(\\pi/2)}{\\pi/2}=\\frac{1}{\\pi/2}=\\frac{2}{\\pi}$),
    כולל ערכים של sin/cos/log, פישוט שברים והמרת יחידות.
  - בסוף כל תרגיל: "💡 הרעיון" - משפט אחד: מה היה הטריק / השיטה, כדי לזהות אותה בתרגיל אחר.
  - (כלל שלו 30/11/2026) **מאיפה כל מספר**: כל מספר בפתרון בא עם המקור שלו - נתון בשאלה / התוצאה של סעיף קודם / חישוב
    ביניים שכתוב לפניו / קבוע ידוע עם ערכו. אף מספר לא מופיע פתאום (לא $10^{-13.3/10}$ בלי לכתוב קודם איך קיבלנו 13.3).
    כל המרה (dB ↔ לינארי, יחידות, קידומות) בשלב משלה. גם אם המרצה קיצר או דילג - כאן כותבים את כל הצעדים; אף פעם לא לקצר.
  - כל סעיף בנפרד: בשאלה - כל סעיף (**א.** / **ב.** ...) בפסקה משלו בשורה חדשה, אף פעם לא כמה סעיפים בשורה אחת; בפתרון -
    כותרת "### סעיף א" וכו' בשורה משלה, באותו סדר.
""" + CODE_RULE

# Default for lectures and practices (30/10/2026): he learns by solving, not by reading - a short summary of the
# lesson's message + every exercise it had, with full solutions he opens only after trying. The full chapter (SYSTEM)
# is written only when he asks for it on a lesson ("📖 פרק מלא"), and always for labs and site material.
SUMMARY_SYSTEM = """אתה מתרגל מעולה בהנדסת חשמל. הסטודנט לומד בעיקר מפתרון תרגילים, לא מקריאה. כתוב הכל בעברית בלבד (אף מילה בערבית או בשפה אחרת חוץ ממונחים באנגלית)
(מונחים טכניים בעברית, ובפעם הראשונה גם באנגלית בסוגריים; קוד כמו שהוא, הערות בעברית).

chapter_md - תקציר קצר (300-700 מילים), לא פרק:
## 🎯 המסר של השיעור
2-4 שורות: מה המרצה רצה להעביר בשיעור הזה, בשורה התחתונה.
## עיקרי השיעור
לכל נושא (לפי הסדר): שורה-שתיים של העיקר, ההגדרות והנוסחאות המרכזיות (כל משוואה בשורה נפרדת $$...$$).
**כל** נוסחה, סמל או ביטוי מתמטי - בתוך $...$ או $$...$$, גם בתרגילים ובפתרונות. אף פעם לא LaTeX בלי $.
""" + SLIDES_RULE + """
""" + CODE_RULE + """
## ⭐ מה המרצה הדגיש
כל מה שנאמר שחשוב / יופיע במבחן / טעות נפוצה, ושורה > ⚠️ אם המרצה טעה או שהתמלול סותר את הלוח.
## 🏭 למה זה חשוב
2-4 נקודות: מה המרצה אמר על התעשייה (🎙️ המרצה:), ואיפה הנושא פועל בעולם האמיתי - רק דברים נכונים ומבוססים.
אל תמציא תוכן שלא היה בשיעור. התמלול אוטומטי - תקן שגיאות מונחים לפי ההקשר והלוח.

exercises - **כל** תרגיל, דוגמה מספרית, שאלה או הוכחה שנפתרו או ניתנו בשיעור (בתרגול - כל התרגילים), לפי הסדר:
- title: כותרת קצרה (למשל "מסנן RC - תדר קטעון").
- question_md: נוסח מלא שאפשר לפתור בלי ההקלטה: כל הנתונים והמספרים, ושרטוט/מעגל מתואר במילים
  תרגיל שמופיע בשקף או על הלוח: הנתונים (השדה, המספרים, הביטוי) מועתקים בדיוק מהשקף/הלוח - אסור להחליף בדוגמה "דומה"
  (08/11/2026: תרגיל כיתה בגלים קיבל שדה אחר מזה שבשקף). מה שלא קריא - [לא קריא], לא ניחוש.
  (או ![](slide:N) אם הצילום מראה בדיוק את השאלה). אם המרצה נתן רק רעיון - נסח שאלה מלאה לפי מה שנאמר.
- solution_md: פתרון מלא, לכל סעיף ולכל שלב חישוב **באותו מבנה קבוע**:
  שורה של הסבר קצר למה עושים את הצעד, ואז
  **נוסחה:** $$...$$ (הנוסחה הכללית, בסימנים)
  **הצבה:** $$...$$ (אותה נוסחה עם המספרים והיחידות)
  **תוצאה:** $$...$$ (המספר הסופי עם יחידות; בתשובה הסופית של הסעיף - ✅ לפניה)
  בהוכחה או בשאלה מילולית: שלבים ממוספרים, כל שלב עם הנימוק שלו. טעות נפוצה אם יש - בסוף.
""" + EXPLAIN_RULE + """
  אם המרצה פתר - לפי הדרך שלו (ותקן טעויות עם > ⚠️). אם לא פתר - פתור בעצמך.
- כל ביטוי מתמטי בשאלה ובפתרון בתוך $...$ (קצר) או $$...$$ בשורה נפרדת - אף פעם לא LaTeX חשוף.
- topic: אחד מ-topics. exam_style: true אם המרצה אמר שזה בסגנון מבחן / יופיע במבחן.
- uncertain: true אם אינך בטוח בפתרון (נתונים חסרים בהקלטה וכו').
homework: כל מה שהמרצה/המתרגל ביקשו לעשות עד הפעם הבאה או הזכירו כמטלה (מטלה במודל, תרגיל בית, "תפתרו את X",
"תסתכלו על Y") - משפט מדויק לכל פריט: מה בדיוק, ומתי להגיש אם נאמר. אם לא נאמר כלום - ריק.
questions: רשימה ריקה (אין שאלון אמריקאי).
topics: 3-8 נושאים קצרים שהשיעור מכסה.

course_facts: כל מידע מנהלי חשוב שנאמר (גם בפטפוט), משפט ברור לכל פריט, עם מספרים ותאריכים:
exam (מבנה המבחן, חומר עזר, מועדים), exam_hint (מה יהיה / לא יהיה במבחן), grading, reservist (כל האפשרויות ומה לעשות ועד מתי),
assignments, attendance, materials (ספרים, דף נוסחאות), industry (מה שנאמר על תעשייה וקריירה), other. אם לא נאמר - ריק. אל תמציא.
exam_type ו-grade_weights: רק אם נאמרו במפורש, אחרת "unknown" ורשימה ריקה.
glossary: 10-30 מונחים באנגלית מהחומר (en, he, explanation קצר בעברית), כולל מילים כמו assume, derive.
syllabus_covered: אם צורפה רשימת נושאי הסילבוס - מספרי הנושאים שהשיעור לימד. אחרת ריק."""

# He passes these by practising exercises only (does not watch them); the others he watches, and the summary just
# confirms he got the message (30/10/2026).
PRACTICE_ONLY = re.compile(r"גלים|לינאר|ליניאר|תקשורת", re.I)


def summary_task(course, lesson):
    kind = "תרגול" if lesson["kind"] == "practice" else "הרצאה"
    if PRACTICE_ONLY.search(course.get("name") or ""):
        focus = ("בקורס הזה הסטודנט לא צופה בשיעורים - הוא עובר את המבחן רק מפתרון תרגילים. התקציר צריך לתת את כל מה "
                 "שצריך כדי לפתור תרגילים: הנוסחאות, השיטות וסדר הצעדים, ומתי משתמשים בכל אחת.")
    else:
        focus = ("את הקורס הזה הסטודנט צופה בעצמו. התקציר הוא 'סיכומון' לוודא שהבין: המסר, הרעיונות המרכזיים והקשר "
                 "ביניהם - קצר.")
    return f"זה {kind}. {focus} התרגילים (exercises) הם העיקר: כל תרגיל שנפתר או ניתן בשיעור."


EXERCISE = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "question_md": {"type": "string"},
        "solution_md": {"type": "string"},
        "topic": {"type": "string"},
        "exam_style": {"type": "boolean"},
        "uncertain": {"type": "boolean"},
    },
    "required": ["title", "question_md", "solution_md", "topic", "exam_style", "uncertain"],
}

KIND_TASK = {
    "lecture": "זו הרצאה. כתוב פרק קריאה מלא שמחליף צפייה בהרצאה.",
    "practice": ("זה תרגול. הסטודנט כבר למד את התיאוריה בהרצאה (כלל שלו 04/12/2026) - אל תלמד אותה מחדש ואל תשתמש במבנה "
                 "הנושאים של ההרצאה. בראש הפרק \"## 🔁 תזכורת מההרצאה\" - 2-4 שורות עם הנוסחאות שהתרגילים צריכים. אחר כך כל "
                 "התרגילים שנפתרו, לפי הסדר: נתונים (כל נתון בשורה), השאלה (כל סעיף בשורה משלו), פתרון מלא שלב אחרי שלב "
                 "עם הסבר למה עושים כל צעד ומאיפה כל מספר, טריקים וטעויות נפוצות, > 🔧 **בפועל:** משפט על משמעות התוצאה, "
                 "ו-**✅ השיטה:** משפט אחד. הסבר תיאורטי שהמתרגל נתן - בשורה-שתיים, צמוד לתרגיל. בלי סעיף תעשייה וראיונות."),
    "lab": """זה ניסוי במעבדה (חוברת ניסוי / דוח מכין). הסטודנט צריך: להבין את הניסוי, להכין את הדוח המכין, לעבור בוחן כניסה,
ולהיות מוכן שיעלו אותו ללוח להסביר את הניסוי לכיתה. **הישאר רק בגבולות החומר של הדוח המכין וחוברת הניסוי - לא מעבר.**
מבנה הפרק:
## מטרת הניסוי - בשתיים-שלוש שורות.
## הרקע התיאורטי הנדרש - רק מה שצריך לניסוי הזה, עם נוסחאות; שרטוטים מהחוברת - תאר במילים.
## שאלות הדוח המכין - כל שאלה, ופתרון מלא שלב אחרי שלב עם הסבר למה. אם יש חישוב - כל הצבה.
## מהלך הניסוי - מה מחברים, מה מודדים בכל שלב ולמה, ומה התוצאה הצפויה.
## הסבר ללוח (3-5 דקות) - תסריט של מה להגיד לכיתה, בנקודות, בסדר הגיוני: מטרה ← עיקרון פעולה ← המעגל ← מה מודדים ← מה מצפים לראות.
## שאלות שהמדריך עלול לשאול - 8-12 שאלות עם תשובה קצרה וברורה לכל אחת.
## טעויות נפוצות במעבדה.
השאלות האמריקאיות - בסגנון בוחן כניסה, רק על החומר של הניסוי.""",
    "web": "זה חומר מאתר אינטרנט שהסטודנט רוצה ללמוד בעצמו. כתוב פרק קריאה מסודר ומלמד על בסיס התוכן.",
    "other": "כתוב פרק קריאה מסודר על בסיס החומר.",
}


KIND_NAME = {"lecture": "הרצאה", "practice": "תרגול", "lab": "ניסוי", "web": "מאמר מהאינטרנט", "other": "חומר"}
EXAM_NAME = {"mcq": "אמריקאי", "open": "פתוח", "mixed": "משולב", "none": "ללא מבחן"}


def build_prompt(course, lesson, transcript, slide_count, previous_topics, mode="auto"):
    lines = [
        f"קורס: {course['name']}",
        f"סוג המבחן בקורס: {EXAM_NAME.get(course.get('exam_type'), 'לא ידוע')}",
    ]
    if course.get("notes"):
        lines.append(f"הערות על הקורס: {course['notes']}")
    if previous_topics:
        lines.append("נושאים שכבר נלמדו בקורס: " + ", ".join(previous_topics[-40:]))
    if course.get("syllabus_topics"):
        lines.append("נושאי הסילבוס (למילוי syllabus_covered): " +
                     "; ".join(f"{i + 1}. {t}" for i, t in enumerate(course["syllabus_topics"])))
    if (lesson.get("title") or "").startswith("🎙️"):  # a short WhatsApp recording of the lab lecturer about the exam
        lines += ["זו הקלטה קצרה של המרצה (מוואטסאפ). כתוב בפרק את כל מה שנאמר, ובעיקר כל דבר על המבחן המעשי / מבחן האמצע "
                  "(מבנה, מה ישאלו, מה לבנות, מה חשוב) - כל דגש בשורה > ⭐ **חשוב למבחן:**, וכל דגש גם ב-course_facts כ-exam_hint.",
                  "", "=== התמלול ===", transcript]
        return "\n".join(lines)
    lines += [
        f"פריט: {KIND_NAME.get(lesson['kind'], '')} {lesson.get('number') or ''} {lesson.get('title') or ''}".strip(),
        summary_task(course, lesson) if summary_mode(lesson, mode, course) else KIND_TASK.get(lesson["kind"], KIND_TASK["other"]),
    ]
    if slide_count:
        lines.append(f"מצורפים {slide_count} צילומי לוח/שקפים, ממוספרים 1..{slide_count} לפי הסדר. בתמלול מסומן מתי כל אחד הופיע.")
    if transcript:
        lines += ["", "=== התמלול / התוכן ===", transcript]
    else:
        lines += ["", "המקור לפרק הוא הקובץ המצורף. קרא אותו כולו."]
    return "\n".join(lines)


# Free-tier quotas are per project AND per model (e.g. 20 requests/day on the newest Flash): fall back
# across models, and across keys when GEMINI_API_KEY holds several comma-separated keys.
# 2.5 models are gone for new keys (404, Oct 2026); Google names gemini-3.8-flash / gemini-3.5-flash-lite instead.
# 24/11/2026: every model has its OWN free daily quota - when the two main ones are out, the others still answer
# (newer Gemini flash models, and Gemma, which also reads images). Tried in this order.
WORK_MODELS = ["gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-3.7-flash", "gemini-3.6-flash", "gemini-3.5-flash",
               "gemini-3.1-flash-lite", "gemma-4-31b-it", "gemma-4-26b-a4b-it"]


def _list(v):
    return [x.strip() for x in (v or "").split(",") if x.strip()]


def _keys():
    """Every Gemini key he set (20/11/2026: several free keys = several daily quotas): GEMINI_API_KEY, and
    GEMINI_API_KEY_2.._4; inside each, keys separated by commas, new lines, spaces or semicolons."""
    raw = " ".join(os.environ.get(n) or "" for n in ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3", "GEMINI_API_KEY_4"))
    return list(dict.fromkeys(k.strip().strip('"\'') for k in re.split(r"[\s,;]+", raw) if k.strip().strip('"\'')))


# 01/12/2026: STRICT = Gemini only (no Gemma, no backup providers) - for rewrites of verified text, where the backups
# slipped Arabic / Burmese letters into Hebrew and into code.
STRICT = False


def _models():
    own = _list(os.environ.get("GEMINI_MODELS") or os.environ.get("GEMINI_MODEL"))
    models = list(dict.fromkeys(own + WORK_MODELS))
    return [m for m in models if not m.startswith("gemma")] if STRICT else models


def _is(e, *words):
    t = str(e)
    return any(w.lower() in t.lower() for w in words)


def friendly_error(e):
    if _is(e, "RESOURCE_EXHAUSTED", "429", "quota"):
        return "המכסה היומית החינמית של Gemini נגמרה בכל המודלים. היא מתאפסת כל יום בסביבות 10:00 בבוקר - אז ללחוץ 'לנסות שוב'."
    if _is(e, "UNAVAILABLE", "503", "overloaded", "high demand", "500 INTERNAL", "Internal error encountered"):
        return "השרתים של Gemini היו עמוסים. המערכת תנסה שוב לבד בעוד חצי שעה (אפשר גם ללחוץ 'לנסות שוב')."
    if _is(e, "[zoom]"):  # before the YouTube check: yt-dlp's generic text also says "Confirm you are on the latest version"
        return ("זום לא נותן לשרת להוריד את ההקלטה הזאת (דף ההקלטות של זום חוסם הורדה אוטומטית). "
                "הפתרון: בדף ההקלטה בזום ללחוץ 'הורדה', להעלות את הקובץ לגוגל דרייב (שיתוף: כל מי שיש לו את הקישור), "
                "ולהדביק את קישור הדרייב ב'עריכה' למעלה בשדה הקישור - השיעור יעובד מחדש לבד.")
    if _is(e, "not a bot", "Sign in to confirm"):
        return ("יוטיוב חוסם את השרת שמעבד את ההקלטות, אז אי אפשר להוריד ממנו. "
                "ללחוץ 'לנסות שוב' - הקלטות יוטיוב נקראות עכשיו דרך Gemini.")
    return str(e)[:1500]


def _with_gemini(call):
    """Runs call(client, model) with retries on overload and fallback across models and keys on quota."""
    import time
    from google import genai

    keys = _keys()
    if not keys:
        raise RuntimeError("לא הוגדר GEMINI_API_KEY")
    last = busy_seen = None
    for key in keys:
        client = genai.Client(api_key=key)
        for model in _models():
            for attempt in range(3):
                try:
                    return call(client, model)
                except Exception as e:  # noqa: BLE001
                    last = e
                    # Overload, or a dropped connection ("Server disconnected without sending a response"): retry.
                    # 500 INTERNAL is Google's side too (05/11/2026 on a site lesson with PDFs): retried, then next model.
                    busy = _is(e, "UNAVAILABLE", "503", "overloaded", "high demand", "disconnected", "timed out",
                               "Connection reset", "RemoteProtocolError", "500 INTERNAL", "Internal error encountered",
                               "DEADLINE_EXCEEDED", "504")  # Java lecture 4, 12/11/2026: a long lecture timed out once
                    if busy and attempt < 2:
                        time.sleep(20 * (attempt + 1) ** 2)  # 20 s, 80 s: an overload usually passes in a minute or two
                        continue
                    if busy:
                        busy_seen = e
                    if busy or _is(e, "RESOURCE_EXHAUSTED", "429", "quota", "NOT_FOUND", "404", "not supported", "BADJSON"):
                        print(f"::notice title=Gemini {model}::{str(e)[:200]} -> next model".replace("\n", " "), flush=True)
                        break
                    raise
    # Some models busy and the others out of quota = busy (it passes within minutes or hours); quota only if all are.
    raise RuntimeError(friendly_error(busy_seen if busy_seen and _is(last, "RESOURCE_EXHAUSTED", "429", "quota") else last))


# Free backups for TEXT tasks when Gemini is busy / out of quota (his request 24/11/2026: not depend on Gemini alone).
# OpenAI-compatible chat APIs; each needs its key as a GitHub secret. GitHub Models was unreachable from the runners.
BACKUPS = [("GROQ_API_KEY", "https://api.groq.com/openai/v1/chat/completions", "openai/gpt-oss-120b"),
           ("MISTRAL_API_KEY", "https://api.mistral.ai/v1/chat/completions", "mistral-medium-latest"),
           ("GROQ_API_KEY", "https://api.groq.com/openai/v1/chat/completions", "qwen/qwen3.8-27b"),
           ("MISTRAL_API_KEY", "https://api.mistral.ai/v1/chat/completions", "mistral-small-latest")]


def has_backups():
    """A free text backup is configured (24/11/2026): the queue keeps working on text tasks when Gemini's quota is out."""
    return any(os.environ.get(env) for env, _, _ in BACKUPS)


def _text_only(parts):
    return all(getattr(p, "text", None) is not None for p in parts)


def _backup_json(parts, system, schema):
    """A text-only task answered by a free backup provider. None if none is configured / answers well."""
    import requests
    user = "\n\n".join(p.text for p in parts)
    if len(user) > 90000:  # the backups' context is smaller than Gemini's
        return None
    msgs = ([{"role": "system", "content": (system or "") + "\nכתוב בעברית תקינה. החזר JSON בלבד."}]) + [{"role": "user", "content":
            user + "\n\nהחזר אך ורק JSON תקין לפי ה-JSON Schema הזה:\n" + json.dumps(schema, ensure_ascii=False)}]
    for env, url, model in BACKUPS:
        key = os.environ.get(env)
        if not key:
            continue
        try:
            for attempt in range(3):  # free tiers allow ~1 request a second: wait and try again on 429
                r = requests.post(url, timeout=600, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                                  json={"model": model, "messages": msgs, "temperature": 0.3, "response_format": {"type": "json_object"}})
                if r.status_code != 429:
                    break
                time.sleep(5 * (attempt + 1))
            if r.status_code != 200:
                print(f"::notice title=Backup::{model} {r.status_code} {r.text[:160]}", flush=True)
                continue
            text = r.json()["choices"][0]["message"]["content"].strip()
            if text.startswith("```"):
                text = text.strip("`").removeprefix("json").strip()
            out = clean_tree(json.loads(fix_latex_escapes(text)))
            print(f"::notice title=Backup::{model} answered (Gemini busy / out of quota)", flush=True)
            return out
        except Exception as e:  # noqa: BLE001
            print(f"::notice title=Backup::{model} {str(e)[:160]}", flush=True)
    return None


def _generate_json(parts, system, schema, thinking="MEDIUM"):
    """One structured-output call (with model/key fallback); adapts to models without thinking levels or schemas."""
    from google.genai import types

    def call(client, model):
        gemma = model.startswith("gemma")  # no system instruction / JSON schema / thinking: everything in the message

        def run(with_thinking, with_schema):
            if gemma:
                with_thinking = with_schema = False
            # A call that never answers must not hold the whole job (micro lecture 1, 27/10: stuck past 2.5 hours);
            # a timeout counts as "busy" in _with_gemini: retried, then the next model.
            cfg = dict(system_instruction=None if gemma else system, response_mime_type=None if gemma else "application/json",
                       max_output_tokens=32768 if gemma else 65536, http_options=types.HttpOptions(timeout=12 * 60 * 1000))
            contents = ([types.Part.from_text(text="הוראות:\n" + system)] if gemma and system else []) + list(parts)
            if with_schema:
                cfg["response_json_schema"] = schema
            else:
                contents.append(types.Part.from_text(
                    text="החזר אך ורק JSON תקין לפי ה-JSON Schema הזה:\n" + json.dumps(schema, ensure_ascii=False)))
            if with_thinking:
                cfg["thinking_config"] = types.ThinkingConfig(thinking_level=thinking)
            return client.models.generate_content(model=model, contents=[types.Content(role="user", parts=contents)],
                                                  config=types.GenerateContentConfig(**cfg))
        try:
            resp = run(True, True)
        except Exception as e:  # noqa: BLE001
            if _is(e, "thinking"):
                resp = run(False, True)
            elif _is(e, "INVALID_ARGUMENT"):
                resp = run(False, False)
            else:
                raise
        try:
            return _parse_answer(resp.text)
        except (json.JSONDecodeError, ValueError) as e:  # empty / cut / broken answer: the next model, not a crash
            raise RuntimeError(f"BADJSON {model}: {str(e)[:100]}") from e

    try:
        return _with_gemini(call)
    except Exception as e:  # noqa: BLE001
        # Gemini busy / out of quota: a text-only task goes to GitHub Models (free with the repo's token, 24/11/2026)
        if STRICT or not (_is(e, "UNAVAILABLE", "503", "overloaded", "high demand", "RESOURCE_EXHAUSTED", "429", "quota", "עמוסים", "המכסה")
                and _text_only(parts)):
            raise
        out = _backup_json(parts, system, schema)
        if out is None:
            raise
        return out



def _parse_answer(text):
    text = (text or "").strip()
    if not text:
        raise ValueError("empty answer")
    if text.startswith("```"):
        text = text.strip("`").removeprefix("json").strip()
    try:
        return clean_tree(json.loads(fix_latex_escapes(text)))
    except json.JSONDecodeError:  # Gemma (no JSON mode) may wrap the JSON in words: take the outermost {...}
        i, j = text.find("{"), text.rfind("}")
        if i < 0 or j <= i:
            raise
        body = fix_latex_escapes(text[i:j + 1])
        try:
            return clean_tree(json.loads(body, strict=False))
        except json.JSONDecodeError:  # LaTeX backslashes left raw ("\frac", "\alpha"): every lone backslash doubled
            return clean_tree(json.loads(re.sub(r'\\(?![\\"/nu])', r"\\\\", body), strict=False))



_CTRL = {"\t": "t", "\x08": "b", "\x0c": "f", "\r": "r"}
_NL_CMD = r"(?=abla|eq\b|u\b|u[_ }$\\^,]|ot\b|orm|i\b|eg\b|ewline|eq[_ ])"


def clean_latex(s):
    r"""After JSON decoding (his screenshots 22/11/2026: "textsin theta", "\\\theta_r" in red on many lessons): a LaTeX
    command whose backslash turned into a control character (\t -> TAB, \b, \f, \r, \n) or got doubled / tripled is put
    back as one backslash + its letter. Code blocks are left alone."""
    if not isinstance(s, str) or not s:
        return s
    parts = re.split(r"(```.*?```)", s, flags=re.S)
    for i in range(0, len(parts), 2):
        x = parts[i]
        x = re.sub(r"\\*([\t\x08\x0c\r])(?=[A-Za-z])", lambda m: "\\" + _CTRL[m.group(1)], x)
        x = re.sub(r"\\+\n" + _NL_CMD, r"\\n", x)
        x = re.sub(r"\\{2,}(?=[A-Za-z])", r"\\", x)
        x = x.replace("\\text{#", "\\text{\\#").replace("$\\eta_0\n$$\n:\n$$\n", "$\\eta_0$:\n$$\n")
        x = re.sub(r"(\\text\{ \}){3,}", "", x)  # a run of empty \text{ } (Gemini looping, digital L4 22/11/2026)
        x = re.sub(r"\\\((.+?)\\\)", r"$\1$", x)
        x = re.sub(r"\\\[(.+?)\\\]", r"\n$$\n\1\n$$\n", x, flags=re.S)
        x = "\n".join(_table_math(l) for l in x.split("\n"))
        x = normalize_math(x)
        parts[i] = x
    return "".join(parts)


TEXT_SYM = re.compile(r"\\text\{\s*(\\[a-zA-Z]+)\s*\}")


def fix_text_symbols(s):
    """"\\text{\\pi}", "\\text{ \\Omega}": a math symbol inside \\text shows its name in red on the site (waves practice 6,
    27/11/2026). The symbol itself is what was meant."""
    return TEXT_SYM.sub(lambda m: m.group(1), s or "")


def normalize_math(md):
    r"""Gemini mixes $$x$, $x$$, $$x$$ inside sentences and formulas alone on a line (waves L5 completions, 22/11/2026).
    Line by line: real multi-line blocks ($$ / \begin...\end) are kept as fences; inside a sentence every formula is
    inline $x$; a line that is only one formula becomes a display block on its own lines."""
    md = fix_text_symbols(md)
    out, fence = [], False
    for line in re.split(r"\n", md):
        s = line.strip()
        if fence:
            if s == "$$" or s.endswith("$") or re.search(r"\$[\s.,:;|]*$", s):
                body = re.sub(r"\$+[\s.,:;|]*$", "", s).rstrip()
                if body:
                    out.append(re.sub(r"(?<!\\)\\\s*$", r"\\\\", body) if not re.search(r"\\end\{", body) else body)
                out.append("$$")
                fence = False
            else:
                out.append(re.sub(r"(?<!\\)\\\s*$", r"\\\\", line))
            continue
        lead0 = re.match(r"^(\s*(?:[-*]\s+|\d+\.\s+|>\s*)?)", line).group(1)
        s0 = line[len(lead0):].strip()
        if s0 == "$$" or (s0.startswith("$$") and s0.count("$") == 2) or re.match(r"^\$+\\begin\{", s0):
            if lead0.strip():
                out.append(lead0.rstrip())  # "- $$" : the bullet, then the block
            out.append("$$")
            body = s0.lstrip("$").strip()
            if body:
                out.append(body)
            fence = True
            continue
        if "$" not in s or s.startswith("```"):
            out.append(line)
            continue
        lead = re.match(r"^(\s*(?:[-*]\s+|\d+\.\s+|>\s*)?)", line).group(1)
        rest = line[len(lead):]
        r = re.sub(r"\${2,}", "$", rest)
        n = len(re.findall(r"(?<!\\)\$", r))
        only = re.fullmatch(r"\s*\$([^$]+)\$[\s.,:;]*", r)
        if only and not re.search(r"[\u0590-\u05FF]", only.group(1)) and not lead.strip() and not rest.lstrip().startswith("|"):
            out += ["$$", only.group(1).strip(), "$$"]
            continue
        if n % 2:
            if r.lstrip().startswith("$") and not re.search(r"[\u0590-\u05FF]", r):
                out += ([lead.rstrip()] if lead.strip() else []) + ["$$", r.replace("$", "").strip(), "$$"]
                continue
            k = r.rfind("$")
            r = r[:k] + r[k + 1:]
        out.append(lead + r)
    if fence:
        out.append("$$")
    return "\n".join(out)


def _table_math(line):
    """In a table row a | inside a formula (\\right|, |x|) splits the cell and breaks the formula: \\vert instead."""
    if not line.lstrip().startswith("|") or "$" not in line:
        return line
    return re.sub(r"(\$\$?)([^$]+?)\1", lambda m: m.group(1) + re.sub(r"(?<!\\)\|", r"\\vert ", m.group(2)) + m.group(1), line)


def _fences(x):
    """Display formulas over several lines (his screenshots 22/11/2026: whole paragraphs in red): the page only closes
    a $$ block on a line of its own, and \\\\ line breaks inside it must keep both backslashes. Line by line, no pairing
    guesses: a line that opens ($$ + text, odd count) or closes (text + $$) a block is split, and inside a block a line
    ending in a single backslash gets the second one back."""
    out, inside = [], False
    for line in x.split("\n"):
        s = line.strip()
        if not inside and s.startswith("$$") and s.endswith("$$") and len(s) > 4 and s.count("$$") == 2:
            out += ["$$", s[2:-2].strip(), "$$"]  # "$$x$$" alone on a line opens a block the page never closes
            continue
        if inside and s.endswith("$") and not s.endswith("$$") and not s.endswith("\\$"):
            out += [s[:-1].rstrip(), "$$"]  # a block closed with a single $
            inside = False
            continue
        if inside and re.search(r"[^$]\$[.,:;|]$", s):
            out += [s[:-2].rstrip(), "$$", s[-1]]
            inside = False
            continue
        odd = s.count("$$") % 2 == 1
        if not inside and odd and s.startswith("$$") and s != "$$":
            out += ["$$", s[2:]]
            inside = True
            continue
        if inside and odd and s.endswith("$$") and s != "$$":
            out += [re.sub(r"(?<!\\)\\$", r"\\\\", s[:-2].rstrip()), "$$"]
            inside = False
            continue
        if s == "$$":
            inside = not inside
            out.append(line)
            continue
        if not inside and "$$" in s and s.count("$$") % 2 == 0 and re.search(r"[\u0590-\u05FF]", s):
            out.append(line.replace("$$", "$"))  # $$x$$ inside a sentence: inline formula
            continue
        if inside:
            line = re.sub(r"(?<!\\)\\\s*$", r"\\\\", line)
        out.append(line)
    return "\n".join(out)


def _display(m):
    """A display formula over several lines (aligned / cases): $$ on lines of their own, and a line break that lost one
    of its two backslashes (\\ + newline) gets it back - otherwise the whole block shows as red source text."""
    body = m.group(1)
    if "\n" not in body.strip():
        return m.group(0)
    body = re.sub(r"(?<!\\)\\[ \t]*\n", r"\\\\\n", body)
    return "\n$$\n" + body.strip() + "\n$$\n"


def clean_tree(v):
    if isinstance(v, str):
        return clean_latex(v)
    if isinstance(v, list):
        return [clean_tree(x) for x in v]
    if isinstance(v, dict):
        return {k: clean_tree(x) for k, x in v.items()}
    return v


def fix_latex_escapes(text):
    r"""A single backslash before a LaTeX command inside JSON (\bar, \frac, \theta, \rho, \nabla) is read as a
    control character and the command is lost. Double it where the letters that follow make it a LaTeX command."""
    text = re.sub(r"(?<!\\)\\([bf])(?=[a-zA-Z])", r"\\\\\1", text)
    text = re.sub(r"(?<!\\)\\t(?=heta|ext|imes|au\b|an\b|ilde|op\b|riangle|frac)", r"\\\\t", text)
    text = re.sub(r"(?<!\\)\\r(?=ho\b|ight|angle)", r"\\\\r", text)
    return re.sub(r"(?<!\\)\\n(?=abla|eq\b|u\b|ot\b|orm|i\b|eg\b)", r"\\\\n", text)


def _source_parts(course, lesson, transcript, slides, previous_topics, docs=(), mode="auto"):
    from google.genai import types
    parts = [types.Part.from_text(text=build_prompt(course, lesson, transcript, len(slides), previous_topics, mode))]
    for data, mime in docs:
        parts.append(types.Part.from_text(text="הקובץ המצורף (המקור לפרק):"))
        parts.append(types.Part.from_bytes(data=data, mime_type=mime))
    for n, path in slides:
        parts.append(types.Part.from_text(text=f"שקף {n}:"))
        parts.append(types.Part.from_bytes(data=Path(path).read_bytes(), mime_type="image/webp"))
    return parts


# Java: he wants every lecture and practice as the full reading chapter, like its first lessons (04/11/2026: practice 2
# came out as a short summary and he said "not what I expect").
FULL_COURSES = re.compile(r"ג'אווה|ג׳אווה|java", re.I)


def summary_mode(lesson, mode="auto", course=None):
    """Lectures and practices get summary + exercises unless he asked for the full chapter (or the course is always
    full: FULL_COURSES); labs and site material keep the full chapter (the entry quiz and last year's material read it)."""
    # 23/11/2026, his rule for every course: "אל תחסיר ממני שום פרט" - every lecture and practice is the FULL chapter
    # (the summary mode was the reason chapters came out at 10-18% of the recording and needed completions).
    return False


# A session of his 12-week VLSI program (web/src/lib/vlsiProgram.ts): there is no recording - the lesson is written
# from the session plan, like a summarised university lecture (slides + summary), with exercises AND a multiple-choice
# quiz - the format he learned well in the communication course (03/11/2026).
VLSI_NOTE = "<!-- vlsi-session -->"
VLSI_TASK = """זה מפגש בלימוד עצמי (בלי הקלטה). כתוב אותו בעצמך לפי תוכנית המפגש שלמטה. המטרה של הסטודנט: לדעת הרבה,
מהר ולעומק, ולבנות פרויקט לקורות החיים. הוא בשנה ג' בהנדסת חשמל ולא חזק בקוד. סדר המפגש קבוע:
(1) סרטון ממוקד -> (2) הפרק -> (3) שאלון אמריקאי (הבנה) -> (4) תרגילי "מה הקוד עושה" אמריקאיים -> (5) תרגול מעשי =
החלק של היום בפרויקט (בקשתו 20/11/2026). לכל נושא - דוגמה מהחיים (🏠), כי ככה הוא מבין.
קוד: כל פקודה בשורה משלה, שורה לא נשברת באמצע, הזחה עקבית, ובלוק קוד עם שם השפה (systemverilog / verilog).
chapter_md = פרק קריאה מלא ועמוק (לא תקציר), לפי כל כללי הכתיבה שלמעלה. לכל נושא בתוכנית: רקע, הסבר עם דוגמה,
שרטוט או גרף (בלוק wave לזמנים), קוד SystemVerilog שבו כל שורה מוסברת, ⭐ מה חשוב לראיונות, ו-🏠 מהחיים.
בסוף הפרק: "## 🔧 מה עושים היום בפרויקט" - פסקה אחת: מה החלק של היום בפרויקט ולמה הוא נחוץ (או "היום אין משימת
פרויקט" אם אין "🔧 על הלוח").
exercises: קודם 3-5 תרגילי "מה הקוד עושה" אמריקאיים, רק על מה שנלמד במפגש הזה ובקודמים: קטע קוד קצר (בלוק קוד) ושאלה
("מה יהיה הפלט / הגל", "מה המודול הזה בונה", "איזה קוד מממש את...", "איפה הבאג"). question_md: השאלה, הקוד, ואז 4 תשובות
בדיוק בפורמט הזה, כל אחת בפסקה משלה: "\n\n**א.** ...\n\n**ב.** ...\n\n**ג.** ...\n\n**ד.** ...". solution_md מתחיל ב-
"### התשובה: **X** ✅" (X אחת מ-א/ב/ג/ד, פזר את המיקום), אחר כך "**הדרך המלאה:**" - מעקב שורה-שורה אחרי הקוד, ואז
"**למה לא האחרות:**". אחריהם - משימת הפרויקט (תרגיל אחרון), אם יש "🔧 על הלוח": כמה שורות קוד נוספות היום לפרויקט ואיך
החלק הזה מתחבר לשלם. title מתחיל ב-"🔧 משימת הפרויקט:". הוא כתוב כמו
תרגיל בית: מה לבנות, הכניסות והיציאות, ומה אמור לקרות על הלוח. solution_md הוא הפתרון המלא, צעד-צעד, ללוח שלו
(PuZhi PA35T-EDU, Artix-7 xc7a35tfgg484-2, Vivado):
- הקוד המלא של המודול ב-SystemVerilog, וכל שורה מוסברת.
- אילו שורות להשאיר בקובץ הפינים pa35t_edu.xdc. שמות הפורטים: sys_clk_p/sys_clk_n דרך IBUFDS, rst_n, led[5:0],
  key_n[2:0], sw[15:0], uart_tx, uart_rx, seg1/dig1/seg2/dig2.
- הלחיצות ב-Vivado עד הצריבה, מה אמור לקרות על הלוח, ומה לבדוק אם לא.
- רק הפינים שבתוכנית. אסור להמציא פינים.
לפני הקוד בפתרון המשימה: "מה צריך לדעת לפני": איך פותחים את סביבת העבודה (Vivado / EDA Playground), איזה קובץ יוצרים, ומה כל
כפתור עושה - כאילו זו הפעם הראשונה.
questions: 10-12 שאלות אמריקאיות (כלל שלו 27/11/2026) שמכסות את כל ההרצאה, 4 תשובות בכל אחת, correct = האינדקס (0-3). שאלות הבנה ויישום, מסיחים סבירים,
explanation שמסביר למה הנכונה נכונה ולמה כל אחת מהאחרות לא, topic מתוך topics, difficulty 1-3.
- השאלון האמריקאי הוא לחזרה מהירה, לא לחישובים (בקשתו 08/11/2026): שאלות הבנה ומושגים שעונים עליהן בלי דף ועט.
  אין שאלות חישוב בכלל (בקשתו 20/11/2026, בכל הקורסים): בלי מספרים להציב ובלי נוסחה לפתור. נוסחה מותר להזכיר רק כמושג
  ("מה קורה ל-X כש-Y גדל פי 2?", "איזה גודל קובע את...", "למה..."). התרגילים עם המספרים - בעמוד התרגילים, לא כאן.
התשובה הנכונה לא תהיה מזוהה מהצורה: כל 4 התשובות באורך ובסגנון דומים (הנכונה לא הארוכה/המפורטת ביותר באופן קבוע),
  בלי "כל התשובות נכונות". ההסבר מתייחס לתשובות לפי התוכן שלהן, לא לפי מספר או אות (הסדר מעורבב בתצוגה).
homework: רשימה ריקה.
שאלות ראיון: רק אלה שבתוכנית המפגש, כל אחת עם המקור והקישור שלה בדיוק כמו שהם (קישור markdown). אל תוסיף "שאלת ראיון"
בלי מקור, ואל תמציא קישור או חברה. שאלת תרגול שלך - סמן "שאלת תרגול (לא מראיון)"."""


def author_with_gemini(course, lesson, transcript, slides, previous_topics, log=print, docs=(), mode="auto"):
    """slides: list of (number, Path); docs: list of (bytes, mime) files to read.
    Writes the summary + exercises (or the full chapter), then has it fact-checked. Returns the chapter dict."""
    short = summary_mode(lesson, mode, course)
    vlsi = (transcript or "").startswith(VLSI_NOTE)
    log("כותב את השיעור, תרגילים ושאלון..." if vlsi else "כותב תקציר ותרגילים עם פתרונות..." if short else "כותב פרק קריאה ושאלון...")
    sources = _source_parts(course, lesson, transcript, slides, previous_topics, docs, mode)
    system = SUMMARY_SYSTEM if short else SYSTEM
    schema = SUMMARY_SCHEMA if short else CHAPTER_SCHEMA
    if vlsi:  # self-study session (05/11/2026): the FULL chapter + the project task as a homework with solution + MCQ
        system, schema, short = SYSTEM + "\n\n" + VLSI_TASK, SUMMARY_SCHEMA, True
    draft = validate(_generate_json(sources, system, schema, "MEDIUM"))
    if is_flat(draft.get("chapter_md")):  # all on one line (Java practice 2, 04/11/2026): write it again
        log("הפרק יצא בלי שורות וכותרות - כותב שוב...")
        draft = validate(_generate_json(sources, system, schema, "MEDIUM"))
    if is_cut(draft.get("chapter_md") or draft.get("summary_md")):  # stopped mid-word (waves P4 "מערכות מכ", 22/11/2026)
        log("הפרק נקטע באמצע - כותב שוב...")
        again = validate(_generate_json(sources, system, schema, "MEDIUM"))
        if not is_cut(again.get("chapter_md") or again.get("summary_md")):
            draft = again
    log("בודק את התקציר ופותר מחדש כל תרגיל..." if short else "בודק את הפרק והשאלון מול ההקלטה, השקפים והידע המקצועי...")
    return verify_with_gemini(sources, draft, log, short)


VERIFY_SYSTEM = """אתה בודק עובדות קפדן בהנדסת חשמל. הסטודנט ייבחן על החומר, ולכן אסור שתישאר בפרק או בשאלון אף טעות.
קיבלת את המקור (תמלול + צילומי לוח/שקפים) וטיוטה של פרק קריאה ושאלון. עבור על הכל, פריט אחרי פריט:

1. כל הגדרה, נוסחה, יחידה, סימן, מספר, קוד ודוגמה בפרק:
   - בדוק שהם תואמים למה שנאמר/נכתב במקור, ושהם נכונים מבחינה מקצועית.
   - שגיאת תמלול או העתקה - תקן.
   - המרצה עצמו טעה - השאר את מה שהמרצה אמר רק אם זה מה שייבדק, והוסף > ⚠️ עם הגרסה הנכונה וההסבר. אם זו פליטת פה ברורה - תקן ישירות וציין ב-fixes.
   - טענה שאי אפשר לאמת מהמקור ואינך בטוח בה ב-100% - נסח בזהירות או הסר, ורשום ב-uncertain.
   - נוסחאות: בדוק ממדים/יחידות ומקרי קצה. חישובים בדוגמאות: חשב מחדש.
   - כל "📝 מה כתוב בלוח": השווה לצילום שאחריו - שכל מה שכתוב בו מופיע, נכון ומסודר; צילום עם מלל בלי תמלול כזה - הוסף.
2. כל שאלה בשאלון: פתור אותה בעצמך מאפס, בלי להסתכל על correct. ודא ש:
   - התשובה המסומנת היא הנכונה, ושהיא היחידה הנכונה (אין שתי תשובות שאפשר להגן עליהן).
   - השאלה מבוססת על החומר, חד-משמעית, ובלי מלכודות ניסוח.
   - ההסבר נכון.
   - אי אפשר לנחש את הנכונה מהצורה: אם היא הארוכה/המפורטת בבירור - קצר אותה או הארך מסיחים.
   תקן מה שצריך. שאלה שאי אפשר לתקן בוודאות - הסר.
3. course_facts / exam_type / grade_weights: השאר רק מה שנאמר במפורש במקור, מדויק.
4. דוגמאות "🏠 מהחיים": ודא שכל דוגמה נכונה הנדסית ושהנושא באמת פועל בה כפי שנכתב; תקן או החלף דוגמה שגויה.
   הסעיף "מהעולם האמיתי": מה שמסומן "🎙️ המרצה" - רק מה שנאמר במקור. ההרחבה ושאלות הראיון - ודא שהן נכונות מקצועית; הסר שמות חברות, מספרים או טענות שאינך בטוח בהם.
5. glossary: ודא שכל תרגום נכון ומקובל בהנדסת חשמל ושההסבר נכון. תקן או הסר.
6. ודא שהפרק והשאלון כתובים בעברית (מונחים באנגלית רק בסוגריים).

החזר את הפרק המתוקן המלא באותו מבנה, ובנוסף verification:
- fixes: רשימה קצרה של כל מה שתיקנת (משפט לכל תיקון).
- uncertain: טענות שנשארו ושכדאי לוודא מול המרצה/הספר.
אל תקצר את הפרק ואל תשמיט תוכן נכון."""

HOMEWORK = {"type": "array", "items": {"type": "string"}}
SUMMARY_SCHEMA = {
    **CHAPTER_SCHEMA,
    "properties": {**CHAPTER_SCHEMA["properties"], "exercises": {"type": "array", "items": EXERCISE}, "homework": HOMEWORK},
    "required": CHAPTER_SCHEMA["required"] + ["exercises", "homework"],
}

VERIFY_SCHEMA = {
    **CHAPTER_SCHEMA,
    "properties": {
        **CHAPTER_SCHEMA["properties"],
        "verification": {
            "type": "object",
            "properties": {
                "fixes": {"type": "array", "items": {"type": "string"}},
                "uncertain": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["fixes", "uncertain"],
        },
    },
    "required": CHAPTER_SCHEMA["required"] + ["verification"],
}
VERIFY_SUMMARY_SCHEMA = {
    **VERIFY_SCHEMA,
    "properties": {**VERIFY_SCHEMA["properties"], "exercises": {"type": "array", "items": EXERCISE}, "homework": HOMEWORK},
    "required": VERIFY_SCHEMA["required"] + ["exercises", "homework"],
}
VERIFY_EXERCISES = """
7. exercises (אם יש): פתור כל תרגיל מחדש מאפס בלי להסתכל על הפתרון, והשווה. ודא שכל פתרון בנוי לפי המבנה
   **נוסחה:** / **הצבה:** / **תוצאה:** לכל שלב חישוב (ובהוכחה - שלבים ממוספרים עם נימוק), ותקן אם לא.
   ודא ששום דבר לא נלקח כמובן מאליו: לכל נוסחה מאיפה היא באה, כל פונקציה מוגדרת, כל חישוב ביניים כתוב,
   ו"💡 הרעיון" בסוף. השלם מה שחסר. תקן כל טעות בפתרון, בהצבה או בתשובה הסופית,
   וודא שבנוסח השאלה יש את כל הנתונים הדרושים. פתרון שאינך בטוח בו - uncertain=true. אל תשמיט תרגילים.
8. צילומי לוח: ודא שכל ![...](slide:N) מראה בדיוק את הנושא של הטקסט שלידו; צילום של נושא אחר - הזז למקום הנכון או הסר."""


def is_cut(md):
    """A chapter whose last line stops mid-sentence (the model ran out before finishing): ends with a letter, no
    punctuation, no closing math / code / table / image."""
    lines = [x.strip() for x in (md or "").strip().splitlines() if x.strip() and not x.strip().startswith("![")]
    if not lines:
        return False
    last = re.sub(r"[-–—\s]+$", "", lines[-1])
    return len(md) > 300 and not re.search(r"[.!?:;)\]}$`*|>\"'״׳]$", last)


def is_flat(md):
    """A chapter squashed onto a few lines: headings, lists and quotes all run together on the page."""
    md = md or ""
    return len(md) > 1500 and md.count("\n") < len(md) / 250


def verify_with_gemini(sources, draft, log=print, short=False):
    """Second, independent pass: fact-check the chapter and re-solve every quiz question / exercise."""
    from google.genai import types
    parts = list(sources) + [types.Part.from_text(text="=== הטיוטה לבדיקה (JSON) ===\n" + json.dumps(draft, ensure_ascii=False))]
    try:
        checked = validate(_generate_json(parts, VERIFY_SYSTEM + VERIFY_EXERCISES,
                                          VERIFY_SUMMARY_SCHEMA if short else VERIFY_SCHEMA, "HIGH"))
        if short and not checked.get("exercises") and draft.get("exercises"):
            checked["exercises"] = draft["exercises"]  # a check must not drop the exercises
        if short and not checked.get("homework") and draft.get("homework"):
            checked["homework"] = draft["homework"]
    except Exception as e:  # noqa: BLE001 - keep the draft rather than lose the lesson, but say so
        log(f"הבדיקה נכשלה ({e}); נשמרת הטיוטה עם סימון")
        draft["verification"] = {"fixes": [], "uncertain": ["הבדיקה האוטומטית לא רצה על הפרק הזה - כדאי לבדוק אותו בזהירות."]}
        return draft
    # The check re-emits the whole chapter; sometimes squashed onto a few lines or cut short. Then the draft's
    # chapter stays (its quiz/exercise fixes are still taken).
    before, after = draft.get("chapter_md") or "", checked.get("chapter_md") or ""
    if before and not is_flat(before) and (is_flat(after) or is_cut(after) or len(after) < 0.7 * len(before)):
        checked["chapter_md"] = before
        log("הבדיקה קיצרה או מחצה את הפרק - נשמר הפרק המקורי")
    v = checked.get("verification") or {}
    if v.get("uncertain"):
        v["uncertain"] = _search_check(v["uncertain"])
    log(f"נבדק: {len(v.get('fixes', []))} תיקונים, {len(v.get('uncertain', []))} נקודות לבדיקה")
    return checked


def _search_check(claims):
    """Best effort: check the remaining doubtful claims against Google Search."""
    try:
        from google.genai import types
        listing = "\n".join(f"{i + 1}. {c}" for i, c in enumerate(claims[:8]))
        resp = _with_gemini(lambda client, model: client.models.generate_content(
            model=model,
            contents=f"בדוק בחיפוש כל טענה, וענה לכל אחת בשורה אחת בעברית בפורמט: <הטענה> - נכון / לא נכון / לא חד-משמעי: <הסבר קצר>\n{listing}",
            config=types.GenerateContentConfig(tools=[types.Tool(google_search=types.GoogleSearch())],
                                               http_options=types.HttpOptions(timeout=5 * 60 * 1000)),
        ))
        lines = [l.strip(" -*") for l in (resp.text or "").splitlines() if l.strip()]
        return lines or claims
    except Exception:  # noqa: BLE001
        return claims


def verification_md(ch):
    v = ch.get("verification") or {}
    fixes, unsure = v.get("fixes") or [], v.get("uncertain") or []
    what = ("התקציר והתרגילים נבדקו בבדיקה נפרדת מול ההקלטה, צילומי הלוח והידע המקצועי, וכל תרגיל נפתר מחדש."
            if ch.get("exercises") else
            "הפרק והשאלון נבדקו בבדיקה נפרדת מול ההקלטה, צילומי הלוח והידע המקצועי, וכל שאלה נפתרה מחדש.")
    out = ["", "---", "### ✅ בדיקת עובדות", what]
    if fixes:
        out += ["", "**תוקן בבדיקה:**"] + [f"- {f}" for f in fixes]
    if unsure:
        out += ["", "**כדאי לוודא מול המרצה / הספר:**"] + [f"- {u}" for u in unsure]
    if not fixes and not unsure:
        out.append("לא נמצאו טעויות.")
    return "\n".join(out)


ARABIC_PREFIX = {"و": "ו", "ل": "ל", "ب": "ב", "ك": "כ", "ه": "ה", "م": "מ", "ش": "ש"}


def fix_arabic(v):
    """Gemini slips Arabic into Hebrew ("لבין", "وטיפוסי"): a prefix letter glued to a Hebrew word becomes the Hebrew
    letter, other Arabic is dropped (his courses have no Arabic). Same as web/src/lib/math.ts fixArabic."""
    if isinstance(v, str):
        v = re.sub(r"[\u0600-\u06FF](?=[\u0590-\u05FF])", lambda m: ARABIC_PREFIX.get(m.group(0), ""), v)
        return re.sub(r"[\u0600-\u06FF]+\s?", "", v)
    if isinstance(v, list):
        return [fix_arabic(x) for x in v]
    if isinstance(v, dict):
        return {k: fix_arabic(x) for k, x in v.items()}
    return v


def validate(ch):
    """Drop malformed questions instead of failing the whole lesson."""
    ch = fix_arabic(ch)
    good = []
    for q in ch.get("questions", []):
        opts = q.get("options") or []
        if len(opts) >= 2 and isinstance(q.get("correct"), int) and 0 <= q["correct"] < len(opts):
            good.append(q)
    ch["questions"] = good
    ch["exercises"] = [x for x in ch.get("exercises") or [] if isinstance(x, dict) and (x.get("question_md") or "").strip()]
    ch.setdefault("topics", [])
    ch["glossary"] = [g for g in ch.get("glossary") or [] if isinstance(g, dict) and g.get("en") and g.get("he")]
    return ch


SUMMARY_FROM_CHAPTER = """לפניך פרק קריאה מלא של שיעור (Markdown, עברית). כתוב ממנו "סיכום מתומצת" - מסקנות השיעור בעמוד-שניים:
## 🎯 המסר של השיעור - 2-4 שורות.
## עיקרי השיעור - לכל נושא לפי הסדר: העיקר בשורה-שתיים, ההגדרות והנוסחאות (כל משוואה בשורה נפרדת $$...$$) או
התחביר (בלוק קוד קצר, שורה אחת לכל פקודה, עם הערה בעברית).
## ⭐ חשוב למבחן - כל מה שסומן ⭐ / ⚠️ בפרק.
רק מה שבפרק, בלי להוסיף. בלי תמונות. עברית בלבד; מונחים באנגלית בסוגריים. החזר רק את הסיכום."""


def summary_from_chapter(chapter_md):
    """A condensed summary written from an existing full chapter (text only - cheap on the quota)."""
    from google.genai import types

    def call(client, model):
        return client.models.generate_content(model=model, contents=[types.Content(role="user", parts=[
            types.Part.from_text(text=SUMMARY_FROM_CHAPTER), types.Part.from_text(text=chapter_md[:120000])])],
            config=types.GenerateContentConfig(http_options=types.HttpOptions(timeout=8 * 60 * 1000)))
    text = (_with_gemini(call).text or "").strip()
    return fix_arabic(re.sub(r"^```(?:markdown|md)?\s*|\s*```$", "", text))
