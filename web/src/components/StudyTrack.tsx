import Link from "next/link";
import Fold from "./Fold";
import { studyTick } from "@/app/(app)/actions";
import { DAY_NAME, type Step, type Week, type studyWeeks } from "@/lib/studyTrack";

type Data = NonNullable<Awaited<ReturnType<typeof studyWeeks>>>;

const israelDay = () => ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
  .indexOf(new Intl.DateTimeFormat("en-US", { timeZone: "Asia/Jerusalem", weekday: "short" }).format(new Date()));

function Open({ s, className }: { s: Step; className: string }) {
  if (!s.href) return null;
  return s.external
    ? <a href={s.href} target="_blank" rel="noreferrer" className={className}>פתח ↗</a>
    : <Link href={s.href} className={className}>פתח</Link>;
}

function Row({ courseId, s }: { courseId: string; s: Step }) {
  return (
    <li className="flex items-center justify-between gap-2 py-2">
      <span className={`text-sm min-w-0 ${s.done ? "text-muted line-through" : ""}`}>
        {s.done ? "✅" : s.waiting ? "⏳" : "⬜"} {s.label}
        {s.note && <span className="text-xs text-muted"> ({s.note})</span>}
        {s.waiting && !s.done && <span className="text-xs text-warn"> · עוד בעיבוד</span>}
      </span>
      <span className="flex items-center gap-2 shrink-0">
        {!s.done && <Open s={s} className="text-xs text-accent" />}
        <form action={studyTick.bind(null, courseId, s.key, !s.done, s.readLesson)}>
          <button className="text-xs text-muted underline">{s.done ? "בטל" : "✓"}</button>
        </form>
      </span>
    </li>
  );
}

function WeekList({ courseId, w, title, open }: { courseId: string; w: Week; title: string; open?: boolean }) {
  const left = w.steps.filter((s) => !s.done).length;
  return (
    <Fold id={`track-${courseId}-w${w.n}`} title={title} hint={left ? `נשארו ${left}` : "✅ נקי"} defaultOpen={open}>
      <ul className="divide-y divide-line">{w.steps.map((s) => <Row key={s.key} courseId={courseId} s={s} />)}</ul>
      {left > 0 && (
        <form action={studyTick.bind(null, courseId, `w${w.n}:all`, true, undefined)} className="mt-2">
          <button className="text-xs text-muted underline">✓ את כל שבוע {w.n} כבר עשיתי – לסמן כנקי</button>
        </form>
      )}
    </Fold>
  );
}

/**
 * The top of a course page (his request 13/12/2026): how to study this course, the next step to do now, what is left
 * from earlier weeks (🔴 debts, oldest first) and this week's checklist.
 */
export default function StudyTrack({ courseId, data }: { courseId: string; data: Data }) {
  const { method, weeks, current } = data;
  const debts = weeks.filter((w) => w.n < current && !w.done);
  const now = weeks.find((w) => w.n === current);
  const clean = weeks.filter((w) => w.n < current && w.done).map((w) => w.n);
  // the next step: the oldest debt first, then this week (a lesson still processing is skipped)
  const next = [...debts, ...(now ? [now] : [])].flatMap((w) => w.steps).find((s) => !s.done && !s.waiting);
  const today = israelDay() === method.day;
  return (
    <section className="space-y-3">
      <div className="card space-y-2">
        <h2 className="font-bold">🧭 איך לומדים בקורס הזה</h2>
        <p className={`text-sm ${today ? "font-semibold text-good" : "text-muted"}`}>
          📅 היום שלך לקורס: יום {DAY_NAME[method.day]}{today ? " – זה היום!" : ""} · שישי = השלמת חובות
        </p>
        <ol className="text-sm space-y-1 list-decimal pr-5">{method.how.map((h) => <li key={h}>{h}</li>)}</ol>
        <details className="text-sm">
          <summary className="cursor-pointer text-accent">🗓️ הדרך למבחן</summary>
          <ul className="mt-1 space-y-0.5">{method.exam.map((e) => <li key={e}>• {e}</li>)}</ul>
        </details>
      </div>

      <div className={`card space-y-2 ${next ? "bg-accent-soft" : ""}`}>
        {next ? (
          <>
            <p className="text-xs text-muted">▶ הצעד הבא{debts.length ? " (קודם החובות)" : ""}</p>
            <p className="font-semibold">{next.label}{next.note ? ` (${next.note})` : ""}</p>
            <div className="flex gap-2">
              {next.href && (next.external
                ? <a href={next.href} target="_blank" rel="noreferrer" className="btn flex-1 text-center">פתח ↗</a>
                : <Link href={next.href} className="btn flex-1 text-center">פתח</Link>)}
              <form action={studyTick.bind(null, courseId, next.key, true, next.readLesson)} className="flex-1">
                <button className="btn-ghost w-full">✓ סיימתי – לצעד הבא</button>
              </form>
            </div>
          </>
        ) : (
          <p className="font-semibold text-good">✅ נקי! הכל עד שבוע {current} סגור. מחכים לשבוע הבא.</p>
        )}
      </div>

      {debts.length > 0 && (
        <div className="space-y-2">
          <p className="text-sm font-semibold text-bad">🔴 חובות משבועות קודמים ({debts.length})</p>
          {debts.map((w) => <WeekList key={w.n} courseId={courseId} w={w} title={`🔴 שבוע ${w.n}`} />)}
        </div>
      )}
      {now && <WeekList courseId={courseId} w={now} title={`📋 שבוע ${now.n} – השבוע שלי`} open />}
      {clean.length > 0 && <p className="text-xs text-good">✅ נקי: שבוע {clean.join(", ")}</p>}
    </section>
  );
}
