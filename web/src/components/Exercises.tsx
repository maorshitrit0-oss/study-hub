"use client";
import { fixArabic } from "@/lib/math";

import { useState } from "react";
import { toggleExercise } from "@/app/(app)/actions";
import Chapter from "./Chapter";

export type Exercise = {
  id: string; title: string | null; question_md: string; solution_md: string | null; topic: string | null;
  source: string; exam_style: boolean; uncertain: boolean; done_at: string | null; label?: string;
  why?: string; // a core exercise: why it was picked (exercise_core.json)
  where?: string; // the exact page / slide in the source (worker/locate.py, or the core pick's "where")
};

/**
 * An exercise written as an exam multiple-choice question (Java / micro, 18/11/2026): "**א.** ..." options and a
 * solution that starts "התשובה: **X**". Then he clicks an answer, sees right / wrong, and the solution opens.
 */
// An option line: "**א.** ...", "**א.**...", "א. ...", "(א) ...", "- **א)** ..." - Gemini writes all of these (his screenshot
// 24/11/2026: an exam-style exercise showed its options as text instead of buttons).
const OPT = /(?:^|\n)[ \t]*(?:[-*][ \t]+)?(?:\*\*)?\(?([אבגדהו])[.)](?:\*\*)?[ \t]+/g;

function mcqOf(q: string, sol: string | null) {
  // "התשובה: **ב**" at the start, or "לכן התשובה הנכונה היא **א**." at the end (Gemini's drills, 24/11/2026); the
  // options block in the question is what makes it a multiple-choice exercise, so a phrase anywhere is safe.
  sol = sol ? fixArabic(sol) : sol;  // "התשובה הנכונה هي ב'" - Gemini slipped into Arabic (24/11/2026)
  const answer = sol?.match(/התשובה(?:\s+הנכונה)?(?:\s+היא)?\s*:?\s*\*\*\s*\(?([אבגדהו])/)?.[1]
    ?? sol?.match(/התשובה\s+הנכונה(?:\s+היא)?\s*:?\s*\(?([אבגדהו])['׳]?(?![\u0590-\u05FF])/)?.[1];
  if (!answer) return null;
  // one line "אפשרויות: א. 3.999, ב. 9.333, ג. 40/9 ..." (exam exercises, 24/11/2026)
  const inline = q.match(/(?:^|\n)[^\n]*?(?:אפשרויות|תשובות)\s*:?\s*(\(?א[.)][^\n]*)$/);
  if (inline && !/\n\s*(\*\*)?\(?ב[.)]/.test(q)) {
    const parts = [...inline[1].matchAll(/\(?([אבגדהו])[.)]\s*([\s\S]*?)(?=[,;]\s*\(?[אבגדהו][.)]\s|\.?\s*$)/g)]
      .map((m) => ({ letter: m[1], md: m[2].trim() }));
    if (parts.length >= 2 && parts.every((m, i) => m.letter === "אבגדהו"[i]))
      return { stem: q.slice(0, q.lastIndexOf(inline[0].trim())), options: parts, answer };
  }
  const marks = [...q.matchAll(OPT)];
  const start = marks.findIndex((m) => m[1] === "א");
  if (start < 0) return null;
  const opts = marks.slice(start);
  // the options must be א, ב, ג... in order
  if (opts.some((m, i) => m[1] !== "אבגדהו"[i])) return null;
  const options = opts.map((m, i) => ({
    letter: m[1],
    md: q.slice(m.index! + m[0].length, i + 1 < opts.length ? opts[i + 1].index : q.length).replace(/\n\n✍️[\s\S]*$/, "").trim(),
  }));
  return options.length >= 2 ? { stem: q.slice(0, opts[0].index), options, answer } : null;
}

/** The formula(s) the solution uses, without the substitution or the result (his request 19/11/2026: he does not know
 *  the formulas by heart and not all are on the formula sheet - he wants the formula, then solves alone). */
function formulaOf(sol: string | null): string | null {
  if (!sol) return null;
  const lines = sol.split("\n");
  const out: string[] = [];
  for (let i = 0; i < lines.length && out.length < 4; i++) {
    const l = lines[i];
    if (/למה לא/.test(l)) break;  // the wrong-options notes are not formulas
    if (!/נוסח[הא]|הקשרים|הכלי/.test(l) || /הצבה|תוצאה/.test(l) || /^\s*-/.test(l)) continue;
    if (l.includes("$")) { out.push(l.replace(/^\*\*\d+\.\s*/, "**").replace(/^#+\s*/, "")); continue; }
    // "**נוסחה:**" with the formula in one of the next lines
    for (let j = i + 1; j < Math.min(lines.length, i + 5); j++) {
      if (/הצבה|תוצאה/.test(lines[j])) break;
      if (lines[j].trim() === "$$") {  // a block: "$$" alone, the formula, "$$" (24/11/2026: the hint showed empty)
        const end = lines.findIndex((x, k) => k > j && x.trim() === "$$");
        if (end > j) { out.push(lines.slice(j, end + 1).join("\n")); i = end; }
        break;
      }
      if (lines[j].includes("$$")) { out.push(lines[j]); i = j; break; }
    }
  }
  return out.length ? out.join("\n\n") : null;
}

/**
 * A solution cut into steps (his request 05/12/2026: open the solution one step at a time, try the next step alone).
 * Blocks are separated by blank lines; a code / $$ formula block stays whole; a heading or a short line ("**שלב 2:**")
 * joins the block after it.
 */
export function stepsOf(md: string): string[] {
  const blocks: string[] = [];
  let cur: string[] = [], fence = "", math = false;
  for (const line of md.split("\n")) {
    const t = line.trim();
    if (!fence && !math && !t) { if (cur.length) blocks.push(cur.join("\n")); cur = []; continue; }
    cur.push(line);
    if (fence) { if (t.startsWith(fence)) fence = ""; }
    else if (/^(```|~~~)/.test(t)) fence = t.slice(0, 3);
    else if (t === "$$" || (t.startsWith("$$") && !t.slice(2).includes("$$"))) math = !math;
    else if (math && t.endsWith("$$")) math = false;
  }
  if (cur.length) blocks.push(cur.join("\n"));
  // The solution's own steps ("**שלב 2:**", "### סעיף ב", "**מקרה 1**"): each step with its formula, substitution, result.
  const mark = (b: string) => /^\s*(#{2,4}\s|(\*\*\s*)?(שלב|סעיף|מקרה|חלק|צעד)\s*[\dאבגדהו]|\*\*\s*[אבגדהו]['׳.)]|\(?[אבגדהו]\)\s)/.test(b);
  const at = blocks.map((b, k) => (mark(b) ? k : -1)).filter((k) => k >= 0);
  if (at.length >= 2) {
    const out = at[0] > 0 ? [blocks.slice(0, at[0]).join("\n\n")] : [];
    at.forEach((k, j) => out.push(blocks.slice(k, at[j + 1] ?? blocks.length).join("\n\n")));
    return out;
  }
  // No step marks: a step ends with its result ("**תוצאה:**"), so formula, substitution and result come together.
  const out: string[] = [];
  let cur2: string[] = [];
  for (const b of blocks) {
    cur2.push(b);
    if (/תוצאה/.test(b) || /^💡/.test(b.trim())) { out.push(cur2.join("\n\n")); cur2 = []; }
  }
  if (cur2.length) { if (out.length && cur2.join("").length < 120) out[out.length - 1] += `\n\n${cur2.join("\n\n")}`; else out.push(cur2.join("\n\n")); }
  return out;
}

/** The solution: one step, then "השלב הבא" (or all at once). */
function StepSolution({ md, slideUrls }: { md: string; slideUrls: Record<number, string> }) {
  const steps = stepsOf(md);
  const [n, setN] = useState(1);
  if (steps.length <= 2) return <Chapter md={md} slideUrls={slideUrls} />;
  return (
    <div className="space-y-3">
      {steps.slice(0, n).map((st, k) => (
        <div key={k} className="border-s-2 border-accent ps-3">
          <p className="text-xs text-muted">שלב {k + 1} מתוך {steps.length}</p>
          <Chapter md={st} slideUrls={slideUrls} />
        </div>
      ))}
      {n < steps.length ? (
        <div className="flex gap-2">
          <button type="button" className="btn flex-1" onClick={() => setN(n + 1)}>👣 השלב הבא ({n + 1}/{steps.length})</button>
          <button type="button" className="btn-ghost" onClick={() => setN(steps.length)}>הצג הכל</button>
        </div>
      ) : (
        <button type="button" className="text-xs text-accent" onClick={() => setN(1)}>↺ להסתיר ולנסות שוב משלב 1</button>
      )}
      {n < steps.length && <p className="text-xs text-muted">✍️ לפני כל לחיצה: לנסות לכתוב את השלב הבא לבד.</p>}
    </div>
  );
}

/** "💡 רמז 1: ..." paragraphs at the start of a solution (the study track's bank, 06/12/2026): each opens on its own. */
export function hintsOf(sol: string | null): { hints: string[]; rest: string | null } {
  if (!sol || !/^💡 רמז \d/m.test(sol)) return { hints: [], rest: sol };
  const hints: string[] = [];
  const rest = sol.split(/\n{2,}/).filter((b) => {
    const m = b.match(/^💡 רמז \d+\s*[:.]\s*([\s\S]*)$/);
    if (m) hints.push(m[1].trim());
    return !m;
  }).join("\n\n");
  return { hints, rest };
}

const SOURCE: Record<string, string> = { lesson: "מהשיעור", homework: "שיעורי בית", exam: "מבחן קודם", sheet: "דף תרגילים" };

/** Exercises to solve on paper: the question, the solution hidden until he has tried, and "✓ פתרתי". */
export default function Exercises({ items, slideUrls = {} }: { items: Exercise[]; slideUrls?: Record<number, string> }) {
  const [done, setDone] = useState(() => new Set(items.filter((x) => x.done_at).map((x) => x.id)));
  const [picked, setPicked] = useState<Record<string, string>>({});
  // Another week's list in the same place (week tabs, 21/11/2026: his week 2 looked unsolved after opening week 3
  // first - the marks of the first list stayed): take the new list's marks.
  const itemsKey = items.map((x) => x.id + (x.done_at ? "1" : "0")).join(",");
  const [shownKey, setShownKey] = useState(itemsKey);
  if (shownKey !== itemsKey) {
    setShownKey(itemsKey);
    setDone(new Set(items.filter((x) => x.done_at).map((x) => x.id)));
    setPicked({});
  }
  if (!items.length) return <p className="text-sm text-muted">אין תרגילים.</p>;
  return (
    <ol className="space-y-4">
      {items.map((x, i) => {
        const solved = done.has(x.id);
        return (
          <li key={x.id} className={`rounded-xl border border-line p-3 ${solved ? "opacity-60" : ""}`}>
            <p className="font-semibold">{i + 1}. {x.title ?? "תרגיל"}</p>
            <p className="text-xs text-muted">
              מקור: {x.label ?? SOURCE[x.source] ?? "-"}{x.where ? ` · 📍 ${x.where}` : ""} · {SOURCE[x.source] ?? ""}{x.exam_style ? " · ⭐ סגנון מבחן" : ""}
            </p>
            {x.why && <p className="text-xs text-accent mt-1">🎯 למה עכשיו: {x.why}</p>}
            {x.topic && /רמה \d/.test(x.title ?? "") && <p className="text-xs mt-1"><span className="rounded-full bg-accent-soft px-2 py-0.5">🏷️ {x.topic}</span></p>}
            {formulaOf(x.solution_md) && (
              <details className="mt-2 rounded-xl bg-accent-soft p-2">
                <summary className="cursor-pointer text-sm text-accent">📐 הנוסחה לשאלה (בלי התשובה)</summary>
                <div className="mt-1"><Chapter md={formulaOf(x.solution_md)!} slideUrls={slideUrls} /></div>
              </details>
            )}
            {(() => {
              const m = mcqOf(x.question_md, x.solution_md);
              if (!m) return <div className="mt-2"><Chapter md={x.question_md} slideUrls={slideUrls} /></div>;
              const choice = picked[x.id];
              // hints open one by one BEFORE choosing (his request 10/12/2026: "I clicked by luck - I want to develop it")
              const { hints, rest } = hintsOf(x.solution_md);
              return (
                <div className="mt-2 space-y-2">
                  <Chapter md={m.stem} slideUrls={slideUrls} />
                  {!choice && hints.map((h, k) => (
                    <details key={k} className="rounded-xl bg-accent-soft px-2 py-1">
                      <summary className="cursor-pointer text-sm text-accent">💡 רמז {k + 1}{k === 0 ? " (הכי עדין)" : k === hints.length - 1 ? " (כמעט הפתרון)" : ""}</summary>
                      <div className="mt-1"><Chapter md={h} slideUrls={slideUrls} /></div>
                    </details>
                  ))}
                  {!choice && <p className="text-xs text-muted">✍️ קודם לפתח על דף עד התוצאה, ורק אז ללחוץ על התשובה שיצאה לך.</p>}
                  {m.options.map((o) => {
                    const tone = !choice ? "border-line" : o.letter === m.answer ? "border-good bg-good/10" : o.letter === choice ? "border-bad bg-bad/10" : "border-line opacity-60";
                    return (
                      <button key={o.letter} type="button" disabled={!!choice}
                        className={`w-full text-start rounded-xl border p-2 flex gap-2 items-start ${tone}`}
                        onClick={() => {
                          setPicked({ ...picked, [x.id]: o.letter });
                          if (o.letter === m.answer && !done.has(x.id)) {  // right on the first try = solved
                            setDone(new Set(done).add(x.id));
                            toggleExercise(x.id, true).catch(() => {});
                          }
                        }}>
                        <b>{o.letter}.</b><div className="flex-1 min-w-0"><Chapter md={o.md} slideUrls={slideUrls} /></div>
                      </button>
                    );
                  })}
                  {choice && (
                    <>
                      <p className={`font-semibold ${choice === m.answer ? "text-good" : "text-bad"}`}>
                        {choice === m.answer ? "✅ נכון!" : `❌ לא נכון – התשובה הנכונה: ${m.answer}`}
                      </p>
                      <p className="text-xs text-muted">✍️ עכשיו לכתוב במחברת את הנימוק, ולהשוות לפתרון:</p>
                      <div className="rounded-xl bg-bg p-2"><Chapter md={rest ?? x.solution_md!} slideUrls={slideUrls} /></div>
                      <button type="button" className="text-xs text-accent" onClick={() => { const n = { ...picked }; delete n[x.id]; setPicked(n); }}>↺ לנסות שוב</button>
                    </>
                  )}
                </div>
              );
            })()}
            {x.solution_md && !mcqOf(x.question_md, x.solution_md) && (() => {
              const { hints, rest } = hintsOf(x.solution_md);
              return (
                <>
                  {hints.map((h, k) => (
                    <details key={k} className="mt-2 rounded-xl bg-accent-soft px-2 py-1">
                      <summary className="cursor-pointer text-sm text-accent">💡 רמז {k + 1}{k === 0 ? " (הכי עדין)" : k === hints.length - 1 ? " (כמעט הפתרון)" : ""}</summary>
                      <div className="mt-1"><Chapter md={h} slideUrls={slideUrls} /></div>
                    </details>
                  ))}
                  <details className="mt-2">
                    <summary className="cursor-pointer text-sm text-accent">פתרון מלא (קודם לפתור לבד על דף)</summary>
                    {x.uncertain && <p className="text-sm text-warn mt-2">⚠️ לא בטוח בפתרון - לבדוק מול המרצה / הפתרון הרשמי.</p>}
                    <div className="mt-2"><StepSolution md={rest ?? ""} slideUrls={slideUrls} /></div>
                  </details>
                </>
              );
            })()}
            <button className={`mt-2 text-sm ${solved ? "text-good" : "text-muted"}`} onClick={() => {
              const next = new Set(done);
              if (solved) next.delete(x.id); else next.add(x.id);
              setDone(next);
              toggleExercise(x.id, !solved).catch(() => {});
            }}>{solved ? "✓ פתרתי · לבטל" : "◻ סמן שפתרתי"}</button>
          </li>
        );
      })}
    </ol>
  );
}
