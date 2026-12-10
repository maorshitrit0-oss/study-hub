import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import remarkBreaks from "remark-breaks";
import rehypeKatex from "rehype-katex";
import { fixTextSymbols, noIndentedCode, promoteLongMath, wrapBareLatex } from "@/lib/math";
import Wave from "./Wave";
import CodeLines from "./CodeLines";

/**
 * Renders a reading chapter; images written as ![..](slide:N) resolve to signed slide URLs. A block between a line
 * ":::hide <title>" and a line ":::" is folded under its title (hints, answers to check yourself - 06/12/2026).
 */
export default function Chapter({ md, slideUrls }: { md: string; slideUrls: Record<number, string> }) {
  if (!/^:::hide/m.test(md)) return <Body md={md} slideUrls={slideUrls} />;
  const parts: { title?: string; md: string }[] = [];
  let cur: string[] = [], title: string | undefined;
  for (const line of md.split("\n")) {
    const open = title === undefined ? line.match(/^:::hide\s*(.*)$/) : null;
    if (open || (title !== undefined && line.trim() === ":::")) {
      parts.push({ title, md: cur.join("\n") });
      cur = [];
      title = open ? open[1] || "להציג" : undefined;
    } else cur.push(line);
  }
  parts.push({ title, md: cur.join("\n") });
  return (
    <>
      {parts.filter((x) => x.md.trim()).map((x, k) => x.title === undefined ? <Body key={k} md={x.md} slideUrls={slideUrls} /> : (
        <details key={k} className="my-2 rounded-xl border border-line px-3 py-2">
          <summary className="cursor-pointer font-medium text-accent">{x.title}</summary>
          <Body md={x.md} slideUrls={slideUrls} />
        </details>
      ))}
    </>
  );
}

function Body({ md, slideUrls }: { md: string; slideUrls: Record<number, string> }) {
  return (
    <div className="chapter">
      <ReactMarkdown
        remarkPlugins={[remarkGfm, remarkMath, remarkBreaks]}
        rehypePlugins={[rehypeKatex]}
        urlTransform={(url) => url}
        components={{
          img: ({ src, alt }) => {
            const m = typeof src === "string" ? src.match(/^slide:(\d+)$/) : null;
            const url = m ? slideUrls[Number(m[1])] : typeof src === "string" && !src.startsWith("study:") ? src : undefined;
            if (!url) return null;
            return (
              <a href={url} target="_blank" rel="noreferrer">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={url} alt={alt ?? ""} loading="lazy" />
              </a>
            );
          },
          // ```wave blocks become computed timing diagrams.
          pre: ({ node, children }) => {
            const code = node?.children?.[0];
            const cls = code && "properties" in code ? String(code.properties?.className ?? "") : "";
            if (/language-wave/.test(cls) && code && "children" in code) {
              const text = code.children.map((c) => ("value" in c ? c.value : "")).join("");
              return <Wave src={text} />;
            }
            // Every other code block: the code, and under it each line in Hebrew (CodeLines).
            const text = code && "children" in code ? code.children.map((c) => ("value" in c ? c.value : "")).join("") : "";
            const lang = cls.match(/language-(\S+)/)?.[1] ?? "";
            if (!text.trim() || /^(text|txt|output|console)$/.test(lang)) return <pre>{children}</pre>;
            return <><pre>{children}</pre><CodeLines code={text} lang={lang} /></>;
          },
          a: ({ href, children }) => <a href={href} target="_blank" rel="noreferrer" className="text-accent underline">{children}</a>,
        }}
      >
        {promoteLongMath(wrapBareLatex(fixTextSymbols(noIndentedCode(md))))}
      </ReactMarkdown>
    </div>
  );
}

/** A short text with formulas (quiz question, option, explanation): same math rendering, no block margins. */
export function Rich({ text }: { text: string }) {
  return (
    <span className="rich">
      <ReactMarkdown remarkPlugins={[remarkGfm, remarkMath, remarkBreaks]} rehypePlugins={[rehypeKatex]}
        components={{ p: ({ children }) => <span className="block">{children}</span> }}>
        {wrapBareLatex(fixTextSymbols(text))}
      </ReactMarkdown>
    </span>
  );
}
