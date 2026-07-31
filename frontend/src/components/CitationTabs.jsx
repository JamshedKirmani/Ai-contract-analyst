import { useState } from "react";

function shortLabel(sourceName) {
  const noExt = sourceName.replace(/\.(txt|pdf|docx)$/i, "");
  const parts = noExt.split(/[_\-]/).filter(Boolean);
  const label = parts.slice(0, 2).join(" ");
  return label.length > 22 ? label.slice(0, 22) + "…" : label;
}

export default function CitationTabs({ sources }) {
  const [openIndex, setOpenIndex] = useState(null);

  if (!sources || sources.length === 0) return null;

  return (
    <div className="mt-2.5">
      <div className="flex flex-wrap gap-1.5">
        {sources.map((src, i) => (
          <button
            key={i}
            onClick={() => setOpenIndex(openIndex === i ? null : i)}
            style={{ animationDelay: `${i * 40}ms` }}
            className={`animate-tab-drop rounded-t-md border-b-2 px-2.5 py-1 font-mono text-[11px] tracking-tight transition-all ${
              openIndex === i
                ? "border-brass-600 bg-brass-500 text-ink-900"
                : "border-ink-600 bg-ink-700 text-brass-400 hover:-translate-y-0.5 hover:border-brass-500"
            }`}
            title={src.source_name}
          >
            {shortLabel(src.source_name)}
            {src.page_number ? `:${src.page_number}` : ""}
          </button>
        ))}
      </div>

      {openIndex !== null && (
        <div className="animate-message-in mt-1.5 rounded-md rounded-tl-none border border-ink-600 bg-ink-800 px-3 py-2.5">
          <p className="mb-1 font-mono text-[11px] text-brass-400">
            {sources[openIndex].source_name}
            {sources[openIndex].page_number
              ? ` · page ${sources[openIndex].page_number}`
              : ""}
          </p>
          <p className="text-[13px] italic leading-relaxed text-parchment-100">
            "{sources[openIndex].text_preview}…"
          </p>
        </div>
      )}
    </div>
  );
}
