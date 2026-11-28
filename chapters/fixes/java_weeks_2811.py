"""Java week-list exercises verified by hand (28/11/2026 night): every snippet compiled and run (T.java in the
session) - all 14 answers right. Wording fixes: (int) cast truncates toward zero (not floor), Java passes the
reference by value, the Dog class shown in the question, code block for the instanceof question."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SP = Path("/tmp/claude-0/-home-user-study-hub/07493fa9-fb63-5beb-830d-81523c08fa4e/scratchpad")
OK = "\n\n> 🔎 נבדק מחדש (28/11): הקוד הודר והורץ – הפלט תואם."


def main():
    xs = {x["id"][:8]: x for x in json.loads((SP / "wl_java.json").read_text(encoding="utf-8"))}
    out = []
    for k, x in xs.items():
        fx = {"id": x["id"], "title": x["title"], "uncertain": False, "lock": True}
        sol, q = x["solution_md"], None
        if k == "417ac933":
            sol = sol.replace(r"\text{Casting}(float/double \rightarrow int) = \lfloor \text{value} \rfloor",
                              r"(\text{int})\,v = \text{קיצוץ החלק השברי (לכיוון 0)}")
            sol = sol.rstrip() + "\n\n> שים לב: זה **קיצוץ** ולא עיגול כלפי מטה – `(int) -4.9` הוא `-4` (הורץ)."
        if k == "d2a1a459":
            sol = sol.replace(r"\text{Reference type: Pass by reference (address)}", r"\text{Reference type: the reference is copied (still by value)}")
            sol = sol.rstrip() + "\n\n> בג'אווה **הכול** מועבר לפי ערך: במערך מועתקת ההפניה, ושתי ההפניות מצביעות על אותו מערך – לכן שינוי של `arr[0]` נראה בחוץ."
        if k == "5a6a33b5":
            q = x["question_md"].replace("מה יודפס בהרצת קטע הקוד הבא?", "מה יודפס בהרצת קטע הקוד הבא?\n```java\nclass Dog {\n    static int dogCount = 0;\n    Dog() { dogCount++; }\n    static void getDogCount() {\n        System.out.println(\"Number of dogs created: \" + dogCount);\n    }\n}\n```")
        if k == "bad4f789":
            q = x["question_md"].replace("class Car {}\nclass Toyota extends Car {}\n...\nCar c = new Toyota();\nSystem.out.println((c instanceof Toyota) + \" \" + (c instanceof Car) + \" \" + c.getClass().getSimpleName());",
                                         "```java\nclass Car {}\nclass Toyota extends Car {}\n// ...\nCar c = new Toyota();\nSystem.out.println((c instanceof Toyota) + \" \" + (c instanceof Car) + \" \" + c.getClass().getSimpleName());\n```")
            assert q != x["question_md"]
        if q:
            fx["question_md"] = q
        fx["solution_md"] = sol.rstrip() + OK
        out.append(fx)
    (HERE.parent / "fix_2811_java_weeks.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    print(len(out))


if __name__ == "__main__":
    main()
