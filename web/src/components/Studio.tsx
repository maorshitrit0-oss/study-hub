"use client";

import Fold from "./Fold";
import { useEffect, useRef, useState, useSyncExternalStore, useTransition } from "react";
import { createMedia, deleteMedia } from "@/app/(app)/actions";
import type { Media } from "@/lib/studio";
import AutoRefresh from "./AutoRefresh";
import Chapter from "./Chapter";

const KIND = { podcast: "🎙️ פודקאסט", video: "🎬 סרטון", examples: "🏠 דוגמאות מהחיים" } as const;
const mmss = (s: number | null) => (s ? `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}` : "");

/**
 * Podcast, video and everyday examples made inside the app from the (fact-checked) chapters.
 * On a lesson page it works on that lesson; on a course page he picks the lessons.
 */
export default function Studio({ courseId, lessons, items, canVideo = false, title }: {
  courseId: string;
  lessons: { id: string; label: string }[]; // one = lesson page; several = pick
  items: Media[] | null;
  canVideo?: boolean;
  title?: string; // self-study: "🎬 סרטון המפגש"
}) {
  const single = lessons.length === 1;
  const [picked, setPicked] = useState<Set<string>>(new Set(lessons.map((l) => l.id)));
  const [msg, setMsg] = useState("");
  const [pending, start] = useTransition();

  if (items === null) return <p className="card text-sm text-warn">כדי להפעיל את הסטודיו צריך להריץ את קוד ה-SQL שלו ב-Supabase (studio.sql).</p>;
  // which lesson an item is for, before it has a title (a waiting / failed item)
  const named = (m: Media) => m.lesson_ids?.map((id) => lessons.find((l) => l.id === id)?.label).filter(Boolean).join(", ");
  // Items waiting for the voice quota: one folded line instead of a card each (09/11/2026 - the page got very long).
  const isWaiting = (m: Media) => m.status === "error" && /מכסה|עמוסים/.test(m.error ?? "");
  const waiting = items.filter(isWaiting);
  const shown = items.filter((m) => !isWaiting(m));
  const busy = items.some((m) => m.status === "queued" || m.status === "processing");

  const make = (kind: keyof typeof KIND) => start(async () => {
    const ids = lessons.filter((l) => picked.has(l.id)).map((l) => l.id);
    const res = await createMedia(courseId, kind, ids, single ? undefined : `${ids.length} שיעורים`);
    setMsg(res.error ? `⚠️ ${res.error}` : "✓ התחיל. זה לוקח כמה דקות - תקבל התראה כשזה מוכן.");
  });

  return (
    <Fold id="studio" title={title ?? "🎧 סטודיו (פודקאסט, סרטון, דוגמאות)"} hint={items.length ? `${items.length}` : undefined}>
     <div className="space-y-3">
      {busy && <AutoRefresh seconds={15} />}
      {!single && (
        <div className="space-y-1 max-h-48 overflow-y-auto text-sm">
          <label className="flex gap-2 font-medium">
            <input type="checkbox" checked={picked.size === lessons.length}
              onChange={(e) => setPicked(new Set(e.target.checked ? lessons.map((l) => l.id) : []))} />
            כל השיעורים
          </label>
          {lessons.map((l) => (
            <label key={l.id} className="flex gap-2">
              <input type="checkbox" checked={picked.has(l.id)} onChange={(e) => setPicked((p) => {
                const n = new Set(p);
                if (e.target.checked) n.add(l.id); else n.delete(l.id);
                return n;
              })} />
              {l.label}
            </label>
          ))}
        </div>
      )}
      <div className="grid grid-cols-2 gap-2">
        <button className="btn" disabled={pending || !picked.size} onClick={() => make("podcast")}>🎙️ צור פודקאסט</button>
        {single && <button className="btn-ghost" disabled={pending || !canVideo} onClick={() => make("video")}
          title={canVideo ? "" : "אין צילומי לוח בשיעור הזה"}>🎬 צור סרטון</button>}
      </div>
      {single && !canVideo && <p className="text-xs text-muted">סרטון נבנה מצילומי הלוח של ההרצאה; בשיעור הזה אין כאלה.</p>}
      {msg && <p className="text-sm">{msg}</p>}

      {waiting.length > 0 && (
        <details className="rounded-xl bg-bg/60 p-3 text-sm">
          <summary className="cursor-pointer text-warn">⏳ {waiting.length} ממתינים למכסת הקול של Gemini – ייווצרו לבד, כמה בכל יום</summary>
          <ul className="mt-2 space-y-1 text-muted">
            {waiting.map((m) => <li key={m.id}>{KIND[m.kind]}{m.title ? ` · ${m.title}` : named(m) ? ` · ${named(m)}` : ""}</li>)}
          </ul>
        </details>
      )}
      {shown.length > 0 && (
        <ul className="space-y-3">
          {shown.map((m) => (
            <li key={m.id} className="rounded-xl bg-bg/60 p-3 space-y-2">
              <div className="flex justify-between gap-2 text-sm">
                <span className="font-medium">{KIND[m.kind]}{m.title ? ` · ${m.title}` : named(m) ? ` · ${named(m)}` : ""} <span className="text-muted">{mmss(m.duration_sec)}</span></span>
                <button className="text-muted" aria-label="מחיקה" onClick={() => confirm("למחוק?") && deleteMedia(m.id)}>×</button>
              </div>
              {(m.status === "queued" || m.status === "processing") && <p className="text-sm text-warn animate-pulse">{m.progress ?? "בתור..."}</p>}
              {m.status === "error" && (/מכסה|עמוסים/.test(m.error ?? "")
                ? <p className="text-sm text-warn">⏳ ממתין למכסת הקול של Gemini - ייווצר לבד אחרי האיפוס (בסביבות 10:00)</p>
                : <p className="text-sm text-bad">⚠️ {m.error}</p>)}
              {m.status === "ready" && m.kind === "podcast" && m.url && <Player kind="audio" url={m.url} />}
              {m.status === "ready" && m.kind === "video" && m.url && <Player kind="video" url={m.url} />}
              {m.status === "ready" && m.kind === "examples" && m.script && (
                <details className="text-sm"><summary className="cursor-pointer text-muted">לפתוח</summary><Chapter md={m.script} slideUrls={{}} /></details>
              )}
              {m.status === "ready" && m.kind !== "examples" && m.script && (
                <details className="text-sm"><summary className="cursor-pointer text-muted">התסריט</summary><Chapter md={m.script} slideUrls={{}} /></details>
              )}
            </li>
          ))}
        </ul>
      )}
     </div>
    </Fold>
  );
}

/**
 * The player keeps the link it started with (08/11/2026: playback stopped after ~30 s - the page refreshes itself every
 * 20 s while another item is being made, each refresh signs a new URL, and a new src restarts / stops the player).
 */
const SPEEDS = [0.75, 1, 1.25, 1.5, 1.75, 2];
const onSpeed = (cb: () => void) => { window.addEventListener("study-speed", cb); return () => window.removeEventListener("study-speed", cb); };
const readSpeed = () => { try { return Number(window.localStorage.getItem("study-speed")) || 1; } catch { return 1; } };

/** Keeps its first src (a re-signed URL would restart playback) and offers any speed; the chosen speed is remembered. */
function Player({ kind, url }: { kind: "audio" | "video"; url: string }) {
  const [src] = useState(url);
  const [failed, setFailed] = useState(false);
  const ref = useRef<HTMLMediaElement | null>(null);
  const rate = useSyncExternalStore(onSpeed, readSpeed, () => 1); // the saved speed, without a hydration mismatch
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.playbackRate = rate;
    el.defaultPlaybackRate = rate;
    (el as HTMLMediaElement & { preservesPitch?: boolean }).preservesPitch = true;
  }, [rate]);
  const pick = (r: number) => {
    try { window.localStorage.setItem("study-speed", String(r)); } catch {}
    window.dispatchEvent(new Event("study-speed"));
  };
  // a new segment resets the rate on some browsers (iOS): put it back
  const keep = () => { if (ref.current && ref.current.playbackRate !== rate) ref.current.playbackRate = rate; };
  return (
    <div className="space-y-1.5">
      {kind === "audio"
        ? <audio ref={(e) => { ref.current = e; }} controls preload="none" src={src} className="w-full" onPlay={keep} onLoadedMetadata={keep} onSeeked={keep} onError={() => setFailed(true)} />
        : <video ref={(e) => { ref.current = e; }} controls playsInline preload="none" src={src} className="w-full rounded-lg" onPlay={keep} onLoadedMetadata={keep} onSeeked={keep} onError={() => setFailed(true)} />}
      {/* 04/12/2026: the media project is over its monthly download quota (402) - say so instead of a dead player */}
      {failed && <p className="text-xs text-amber-600">⏸️ הסרטון לא נטען: שרת הסרטונים עבר את מכסת ההורדות החודשית החינמית ונחסם עד שהיא מתאפסת (12/12). הפרק, השאלון והתרגילים עובדים כרגיל.</p>}
      <div className="flex flex-wrap items-center gap-1 text-xs" dir="ltr">
        <span className="text-slate-400 mr-1">מהירות</span>
        {SPEEDS.map((r) => (
          <button key={r} type="button" onClick={() => pick(r)}
            className={`rounded-full px-2 py-0.5 border ${r === rate ? "bg-blue-600 border-blue-600 text-white" : "border-slate-300 dark:border-slate-600"}`}>
            {r}×
          </button>
        ))}
      </div>
    </div>
  );
}
