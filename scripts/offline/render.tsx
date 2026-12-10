// Offline copy (12-22/12/2026): pack.json of one course -> one printable HTML page, rendered with the app's own
// Chapter / Rich components (same KaTeX, same math fixes). Usage: node render.js <packDir> <out.html>
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { renderToStaticMarkup } from "react-dom/server";
import Chapter, { Rich } from "@/components/Chapter";

const [dir, outFile] = process.argv.slice(2);
const pack = JSON.parse(readFileSync(`${dir}/pack.json`, "utf8"));
const MEDIA = "https://zpjjrsgosphapghxlbsl.supabase.co/storage/v1/object/public/media/";
const rank: Record<string, number> = { lecture: 0, practice: 1, other: 2, lab: 3, web: 4 };
const kindName: Record<string, string> = { lecture: "הרצאה", practice: "תרגול", lab: "מעבדה" };
const HEB = ["א", "ב", "ג", "ד", "ה", "ו", "ז", "ח", "ט", "י", "יא", "יב", "יג", "יד", "טו"];

type Ex = { id: string; title?: string; question_md?: string; solution_md?: string };
// A course studied in "מפגש" sessions (random signals): the sessions are his reading, the recorded lectures an appendix.
const isSession = (l: any) => l.kind === "other" && /^מפגש/.test(l.title || "");
const sessions = pack.lessons.some(isSession);
const group = (l: any) => l.kind === "web" ? 2 : sessions && !isSession(l) ? 1 : 0;
const lessons = [...pack.lessons].sort((a, b) => group(a) - group(b) ||
  (a.kind === "web" ? 0 : (a.number ?? 99) - (b.number ?? 99)) || (rank[a.kind] ?? 9) - (rank[b.kind] ?? 9)
  || String(a.created_at).localeCompare(String(b.created_at)));
const weeks: Record<string, { practice?: string[]; exam?: { id: string }[] }> = pack.weeks || {};
const weekEx: Record<string, Ex> = pack.week_exercises || {};
const inWeek = new Set(Object.values(weeks).flatMap((w) => [...(w.practice || []), ...(w.exam || []).map((e) => e.id)]));

const slideUrls = (id: string, md: string) => {
  const out: Record<number, string> = {};
  for (const m of md.matchAll(/\(slide:(\d+)\)/g)) {
    const n = Number(m[1]);
    const f = `${dir}/slides/${id}/slide_${String(n).padStart(3, "0")}.jpg`;
    if (existsSync(f)) out[n] = `data:image/jpeg;base64,${readFileSync(f).toString("base64")}`;
  }
  return out;
};
const videoUrl = (p: string) => p.startsWith("m:") ? MEDIA + p.slice(2).split("/").map(encodeURIComponent).join("/") : null;
const title = (l: any) => (l.kind === "web" ? `📎 נספח: ${l.title}` : group(l) === 1 ? `📎 נספח – ${kindName[l.kind] ?? ""} ${l.number ?? ""} (הקלטה) · ${l.title ?? ""}` : l.kind === "other" ? l.title : `${kindName[l.kind] ?? ""} ${l.number ?? ""} · ${l.title ?? ""}`).trim();
const anchor = (l: any) => `l-${l.id.slice(0, 8)}`;

const printed = new Map<string, string>();
function Exercises({ list, head, where }: { list: Ex[]; head: string; where: string }) {
  if (!list.length) return null;
  const before = new Map(list.map((x) => [x.id, printed.get(x.id)]));
  for (const x of list) if (!printed.has(x.id)) printed.set(x.id, where);
  return (
    <section className="ex">
      <h2>{head}</h2>
      {list.map((x, i) => (
        <div key={x.id} className="exercise">
          <h3>תרגיל {i + 1}{x.title ? ` – ${x.title}` : ""}</h3>
          <Chapter md={x.question_md || ""} slideUrls={{}} />
          {before.get(x.id)
            ? <p className="links">✍️ הפתרון מופיע ב: {before.get(x.id)}</p>
            : <div className="sol"><h4>✍️ פתרון</h4><Chapter md={x.solution_md || "(אין פתרון שמור)"} slideUrls={{}} /></div>}
        </div>
      ))}
    </section>
  );
}

function Quiz({ qs }: { qs: any[] }) {
  if (!qs.length) return null;
  return (
    <section className="quiz">
      <h2>📝 חידון ({qs.length} שאלות)</h2>
      <ol>
        {qs.map((q, i) => (
          <li key={i}><Rich text={q.question} />
            <ol className="opts">{(q.options || []).map((o: string, k: number) => <li key={k}><span className="ol">{HEB[k]}.</span> <Rich text={o} /></li>)}</ol>
          </li>
        ))}
      </ol>
      <h3>תשובות והסברים</h3>
      <ol className="answers">
        {qs.map((q, i) => <li key={i}><b>{HEB[q.correct] ?? q.correct + 1}.</b> <Rich text={q.explanation || ""} /></li>)}
      </ol>
    </section>
  );
}

// Week sets come after the last lesson of their week (study order: lecture -> practice -> exercises).
const lastOfWeek: Record<string, string> = {};
for (const l of lessons) if (l.kind !== "web" && l.number && weeks[String(l.number)]) {
  const k = String(l.number), cur = lessons.find((x) => x.id === lastOfWeek[k]);
  if (!(cur && isSession(cur) && !isSession(l))) lastOfWeek[k] = l.id;
}
const today = new Date().toLocaleDateString("he-IL");

const body = (
  <>
    <header className="cover">
      <h1>{pack.course.name}</h1>
      <p>עותק למבחנים – כל החומר שמוכן באתר, בסדר הלימוד ({today}).</p>
      <p>בכל שיעור: הפרק המלא, החידון עם התשובות, התרגילים עם פתרונות, וקישור לסרטון ההסבר אם יש.
        את הסרטונים שומרים בפרויקט השני, והקישורים אליהם עובדים גם כשהאתר חסום (12–22/12).</p>
      <h2>תוכן</h2>
      {existsSync(`${dir}/formula_sheet.md`) && <p><a href="#sheet">📄 דף נוסחאות</a></p>}
      <ol className="toc">{lessons.map((l) => <li key={l.id}><a href={`#${anchor(l)}`}>{title(l)}</a></li>)}</ol>
    </header>
    {existsSync(`${dir}/formula_sheet.md`) && (
      <article className="lesson" id="sheet"><h1>📄 דף נוסחאות</h1>
        <Chapter md={readFileSync(`${dir}/formula_sheet.md`, "utf8").replace(/^>.*נבנה.*\n/m, "").replace(/<!--.*?-->/g, "")} slideUrls={{}} />
      </article>
    )}
    {lessons.map((l) => {
      const wk = Object.entries(lastOfWeek).find(([, id]) => id === l.id)?.[0];
      const w = wk ? weeks[wk] : undefined;
      const wList = w ? [...(w.practice || []), ...(w.exam || []).map((e) => e.id)].map((id) => weekEx[id]).filter(Boolean) : [];
      const own = (l.exercises || []).filter((x: Ex) => !inWeek.has(x.id));
      return (
        <article key={l.id} id={anchor(l)} className="lesson">
          <h1>{title(l)}</h1>
          <p className="links">
            {l.source_url && <>🔗 מקור: <a href={l.source_url}>{l.source_url}</a><br /></>}
            {(l.videos || []).map((p: string, k: number) => videoUrl(p) && <span key={k}>🎬 סרטון הסבר: <a href={videoUrl(p)!}>{videoUrl(p)}</a><br /></span>)}
          </p>
          <Chapter md={l.chapter_md} slideUrls={slideUrls(l.id, l.chapter_md)} />
          <Quiz qs={l.questions || []} />
          <Exercises list={own} head="🧮 תרגילים מהשיעור" where={title(l)} />
          {wList.length > 0 && <Exercises list={wList} head={`🏋️ תרגילי שבוע ${wk}`} where={`${title(l)} – תרגילי שבוע ${wk}`} />}
        </article>
      );
    })}
  </>
);

const css = readFileSync(process.env.KATEX_CSS!, "utf8").replace(/url\(fonts\//g, `url(file://${process.env.KATEX_CSS!.replace(/katex\.min\.css$/, "")}fonts/`);
writeFileSync(outFile, `<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8"><title>${pack.course.name}</title>
<style>${css}
body{font-family:"Noto Sans Hebrew","Noto Sans","DejaVu Sans",Arial,sans-serif;color:#111;font-size:11pt;line-height:1.6;margin:0}
a{color:#1a56c4;word-break:break-all}
.cover{page-break-after:always}.cover h1{font-size:26pt;margin-top:3cm}
.toc li{margin:.15em 0}
.lesson{page-break-before:always}
.lesson>h1{font-size:18pt;border-bottom:3px solid #1a56c4;padding-bottom:.2em}
.links{font-size:9pt;color:#444}
.chapter h2{font-size:14pt;border-bottom:1px solid #ccc;margin:1.2em 0 .4em;break-after:avoid}
.chapter h3{font-size:12pt;margin:1em 0 .3em;break-after:avoid}
.chapter p{margin:.5em 0}.chapter ul{list-style:disc}.chapter ul,.chapter ol{padding-inline-start:1.4em}
.chapter blockquote{margin:.8em 0;padding:.5em .9em;background:#eef3fc;border-inline-start:4px solid #1a56c4;border-radius:6px}
.chapter pre{direction:ltr;text-align:left;white-space:pre-wrap;font-size:8.5pt;background:#f4f4f4;border:1px solid #ddd;padding:.6em;border-radius:6px}
.chapter code{direction:ltr;unicode-bidi:isolate;font-family:"DejaVu Sans Mono",monospace;font-size:.9em}
.chapter table{border-collapse:collapse;margin:.8em 0}.chapter th,.chapter td{border:1px solid #bbb;padding:.25em .5em}
.chapter img{max-width:100%;max-height:12cm;display:block;margin:.6em auto;border:1px solid #ccc;border-radius:6px;break-inside:avoid}
.katex-display{direction:ltr;margin:.5em 0;overflow:visible}.katex{direction:ltr;unicode-bidi:isolate;font-size:1.05em}
.katex-display>.katex{white-space:normal}
details{border:1px solid #ccc;border-radius:6px;padding:.3em .6em;margin:.5em 0}details>summary{font-weight:700}
.quiz,.ex{margin-top:1.5em;border-top:2px dashed #999;padding-top:.5em}
.quiz h2,.ex h2{font-size:15pt}.opts{list-style:none;padding-inline-start:.5em}.ol{font-weight:700}
.rich .block{display:inline}
.exercise{margin:1em 0 1.5em}.exercise h3{font-size:12.5pt;background:#f0f0f0;padding:.2em .4em}
.sol{border-inline-start:3px solid #2a9d4b;padding-inline-start:.7em;margin-top:.6em}.sol h4{color:#2a9d4b;margin:.2em 0}
</style></head><body>${renderToStaticMarkup(body).replace(/<details/g, "<details open")}</body></html>`);
console.log("ok", lessons.length, "lessons");
