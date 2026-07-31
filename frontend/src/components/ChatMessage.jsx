import CitationTabs from "./CitationTabs.jsx";

export default function ChatMessage({ role, text, sources }) {
  const isUser = role === "user";
  const isPending = !isUser && !text;

  return (
    <div
      className={`animate-message-in flex ${
        isUser ? "justify-end" : "justify-start"
      }`}
    >
      <div className={`max-w-[75%] ${isUser ? "items-end" : "items-start"}`}>
        <div
          className={`px-4 py-2.5 text-[15px] leading-relaxed ${
            isUser
              ? "rounded-2xl rounded-br-sm bg-burgundy-500 text-parchment-100"
              : "rounded-2xl rounded-bl-sm border-l-2 border-ledger-500 bg-ink-800 font-serif text-parchment-100"
          }`}
        >
          {isPending ? (
            <div className="flex items-center gap-1.5 py-0.5">
              <span className="dot h-1.5 w-1.5 rounded-full bg-ledger-400" style={{ animationDelay: "0ms" }} />
              <span className="dot h-1.5 w-1.5 rounded-full bg-ledger-400" style={{ animationDelay: "0.15s" }} />
              <span className="dot h-1.5 w-1.5 rounded-full bg-ledger-400" style={{ animationDelay: "0.3s" }} />
            </div>
          ) : (
            text
          )}
        </div>
        {!isUser && !isPending && <CitationTabs sources={sources} />}
      </div>
    </div>
  );
}
