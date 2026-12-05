"use client";

import { useState, type ReactNode } from "react";
import Link from "next/link";
import { answerQuestion } from "@/app/(app)/actions";
import type { Question } from "@/lib/types";
import { Rich } from "./Chapter";

type Q = Omit<Question, "explanation"> & { explanation?: string | null };

/**
 * The order the options are shown in (06/11/2026, he noticed the right answer was almost always first): a fixed shuffle
 * per question (seeded by its id, so it does not jump on reload), the same for old and new quizzes. Answers are still
 * recorded by the original index.
 */
function order(id: string, n: number) {
  let h = 2166136261;
  for (let i = 0; i < id.length; i++) h = Math.imul(h ^ id.charCodeAt(i), 16777619);
  const rnd = () => { h = Math.imul(h ^ (h >>> 15), 2246822507); h = Math.imul(h ^ (h >>> 13), 3266489909); h ^= h >>> 16; return (h >>> 0) / 4294967296; };
  const p = Array.from({ length: n }, (_, k) => k);
  for (let k = n - 1; k > 0; k--) { const j = Math.floor(rnd() * (k + 1)); [p[k], p[j]] = [p[j], p[k]]; }
  return p;
}

/** Words of a text for matching a question to a chapter heading (Hebrew prefixes ו/ה/ב/ל/מ/ש/כ dropped once). */
function words(t: string) {
  return new Set((t.toLowerCase().replace(/\$[^$]*\$/g, " ").match(/[a-z]{3,}|[\u05d0-\u05ea"'׳״]{3,}/g) ?? [])
    .map((w) => w.replace(/["'׳״]/g, "")).map((w) => (/^[והבלמשכ][\u05d0-\u05ea]{3,}$/.test(w) ? w.slice(1) : w)).filter((w) => w.length >= 3));
}

/**
 * The chapter topic that explains a question (his request 05/12/2026: after a wrong answer, a link straight to the topic
 * to read instead of the whole chapter). Reads the chapter's headings from the page; a word shared by many headings
 * counts less. null when nothing matches.
 */
function topicFor(root: HTMLElement, q: Q): { el: HTMLElement; title: string } | null {
  const hs = [...root.querySelectorAll<HTMLElement>(".chapter h2, .chapter h3")].map((el) => {
    const c = el.cloneNode(true) as HTMLElement;
    c.querySelectorAll(".katex-mathml").forEach((m) => m.remove());  // the formula once, not its TeX twice
    const title = (c.textContent ?? "").trim();
    return { el, title, w: words(title) };
  }).filter((h) => h.title && !/בדיקת עובדות|סיכום הפרק|שאלות לחזרה/.test(h.title));
  if (!hs.length) return null;
  const df = new Map<string, number>();
  hs.forEach((h) => h.w.forEach((w) => df.set(w, (df.get(w) ?? 0) + 1)));
  const topic = words(q.topic ?? "");
  const body = words(`${q.question} ${q.options[q.correct] ?? ""} ${q.explanation ?? ""}`);
  let best: (typeof hs)[number] | null = null, top = 0;
  for (const h of hs) {
    let s = 0;
    h.w.forEach((w) => { s += ((topic.has(w) ? 2 : 0) + (body.has(w) ? 1 : 0)) / (df.get(w) ?? 1); });
    if (s > top) { top = s; best = h; }
  }
  return best && top >= 0.5 ? { el: best.el, title: best.title } : null;
}

/**
 * One question at a time; feedback is instant and the answer is recorded in the background. "לא יודע" shows the answer
 * with its explanation instead of a random guess; it counts as a miss (chosen -1), so the topic comes back in review.
 */
export default function Quiz({ questions, title = "שאלון", end, chapterId }: {
  questions: Q[]; title?: string;
  chapterId?: string; // the DOM id of the lesson's chapter on this page: a wrong answer links to its topic there
  end?: (results: Record<string, boolean>, again: () => void) => ReactNode; // a custom end screen (the warm-up)
}) {
  const [results, setResults] = useState<Record<string, boolean>>({});
  const [i, setI] = useState(0);
  const [chosen, setChosen] = useState<number | null>(null);
  const [correct, setCorrect] = useState<number | null>(null);
  const [score, setScore] = useState(0);
  const [where, setWhere] = useState<{ el: HTMLElement; title: string } | null>(null);
  const [back, setBack] = useState<HTMLElement | null>(null); // after a jump to the chapter: the way back to the question
  const done = i >= questions.length;

  if (!questions.length) return <p className="text-muted">אין שאלות.</p>;

  if (done && end) return <>{end(results, () => { setI(0); setScore(0); setChosen(null); setCorrect(null); setResults({}); })}</>;
  if (done) {
    const p = Math.round((100 * score) / questions.length);
    return (
      <div className="text-center space-y-3 py-4">
        <div className="text-4xl font-bold">{p}%</div>
        <p>{score} מתוך {questions.length} נכונות. {p === 100 ? "מושלם! 🎉 ממשיכים הלאה." : p >= 80 ? "טוב מאוד – ממשיכים הלאה 👍" : "פחות מ-80% – לחזור על הפרק ולענות שוב 🔁"}</p>
        <button className="btn" onClick={() => { setI(0); setScore(0); setChosen(null); setCorrect(null); }}>שוב</button>
      </div>
    );
  }

  const q = questions[i];
  const shown = order(q.id, q.options.length); // shown[k] = original index of the option shown at place k
  const right = shown.indexOf(q.correct);
  function pick(k: number) {
    if (chosen !== null || correct !== null) return;
    setChosen(k);
    setCorrect(right);
    if (right === k) setScore((s) => s + 1);
    const root = chapterId ? document.getElementById(chapterId) : null;
    setWhere(right !== k && root ? topicFor(root, q) : null);
    setResults((r) => ({ ...r, [q.id]: right === k }));
    answerQuestion(q.id, k < 0 ? -1 : shown[k]).catch(() => {});
  }

  return (
    <div className="space-y-4">
      <div className="flex justify-between text-sm text-muted">
        <span>{title}</span>
        <span>{i + 1} / {questions.length}{q.topic ? ` · ${q.topic}` : ""}</span>
      </div>
      <div className="font-medium text-lg leading-relaxed"><Rich text={q.question} /></div>
      <ol className="space-y-2">
        {shown.map((orig, k) => {
          const opt = q.options[orig];
          let cls = "border-line";
          if (correct !== null && k === correct) cls = "border-good bg-good-soft";
          else if (chosen === k && correct !== null) cls = "border-bad bg-bad-soft";
          else if (chosen === k) cls = "border-accent";
          return (
            <li key={k}>
              <button onClick={() => pick(k)} disabled={chosen !== null}
                className={`w-full text-start flex gap-3 items-start rounded-xl border-2 px-3 py-3 ${cls}`}>
                <span className="font-bold text-muted">{k + 1}.</span>
                <span className="min-w-0"><Rich text={opt} /></span>
              </button>
            </li>
          );
        })}
      </ol>
      {correct === null && (
        <button className="btn-ghost w-full" onClick={() => pick(-1)}>🤷 לא יודע - תראה לי את התשובה</button>
      )}
      {correct !== null && (
        <div className={`rounded-xl p-3 ${chosen === correct ? "bg-good-soft" : "bg-bad-soft"}`}>
          <p className="font-semibold mb-1">{chosen === correct ? "נכון ✓" : chosen === -1 ? `התשובה היא ${correct + 1} - קרא את ההסבר` : `לא נכון - התשובה היא ${correct + 1}`}</p>
          {q.explanation && <div className="text-sm"><Rich text={q.explanation} /></div>}
          {chosen !== correct && where && (
            <button type="button" className="mt-2 text-sm text-accent underline text-start" onClick={(e) => {
              const box = document.getElementById(chapterId!);
              if (box instanceof HTMLDetailsElement) box.open = true;
              setBack(e.currentTarget.closest("section, .card") as HTMLElement | null ?? e.currentTarget);
              where.el.classList.add("hl");
              setTimeout(() => where.el.classList.remove("hl"), 2500);
              where.el.scrollIntoView({ behavior: "smooth", block: "start" });
            }}>📖 לקרוא את הנושא בפרק: {where.title}</button>
          )}
          {chosen !== correct && !chapterId && q.lesson_id && (
            <Link href={`/lessons/${q.lesson_id}#chapter-${q.lesson_id}`} className="mt-2 block text-sm text-accent underline">📖 לפרק של השיעור</Link>
          )}
        </div>
      )}
      {back && (
        <button type="button" className="btn fixed bottom-4 start-4 z-50 shadow-lg" onClick={() => { back.scrollIntoView({ behavior: "smooth", block: "center" }); setBack(null); }}>
          ↩️ חזרה לשאלה
        </button>
      )}
      {correct !== null && (
        <button className="btn w-full" onClick={() => { setI(i + 1); setChosen(null); setCorrect(null); setWhere(null); setBack(null); }}>
          {i + 1 < questions.length ? "לשאלה הבאה" : "לסיכום"}
        </button>
      )}
    </div>
  );
}
