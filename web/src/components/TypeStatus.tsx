"use client";

import { useState } from "react";
import { setTypeStatus } from "@/app/(app)/actions";

const NEXT = { new: "card", card: "solo", solo: "new" } as const;
const LABEL = { new: "⚪ לא התחלתי", card: "🟡 עם כרטיס", solo: "🟢 לבד" } as const;

/** His status for one question type; a tap moves it on (not started → with the card → alone → not started). */
export default function TypeStatus({ id, status }: { id: string; status: keyof typeof LABEL }) {
  const [s, setS] = useState(status);
  return (
    <button type="button" className="shrink-0 rounded-full border border-line px-2 py-0.5 text-xs"
      onClick={() => { const n = NEXT[s]; setS(n); setTypeStatus(id, n).catch(() => setS(s)); }}>
      {LABEL[s]}
    </button>
  );
}
