import { useEffect, useRef, useState } from "react";
import Sidebar from "./components/Sidebar.jsx";
import ChatMessage from "./components/ChatMessage.jsx";
import { createSession, streamMessage } from "./api.js";

const SUGGESTED_QUERIES = [
  "What does the termination clause say?",
  "Is there an exclusivity provision?",
  "Summarize the payment terms",
];

export default function App() {
  const [sessionId, setSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const scrollRef = useRef(null);

  useEffect(() => {
    startSession();
  }, []);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, loading]);

  async function startSession() {
    setError(null);
    try {
      const id = await createSession();
      setSessionId(id);
      setMessages([]);
    } catch (e) {
      setError("Couldn't connect to the backend. Is the API running on port 8000?");
    }
  }

  async function handleSend(text) {
    const message = (text ?? input).trim();
    if (!message || !sessionId || loading) return;

    // Push the user's message, plus an empty assistant placeholder that
    // fills in as tokens stream in. ChatMessage shows typing dots for it
    // until the first token (or sources) arrives.
    setMessages((prev) => [
      ...prev,
      { role: "user", text: message },
      { role: "assistant", text: "", sources: [] },
    ]);
    setInput("");
    setLoading(true);
    setError(null);

    try {
      await streamMessage(sessionId, message, {
        onSources: (sources) => {
          setMessages((prev) => {
            const updated = [...prev];
            updated[updated.length - 1] = { ...updated[updated.length - 1], sources };
            return updated;
          });
        },
        onToken: (fullTextSoFar) => {
          setMessages((prev) => {
            const updated = [...prev];
            updated[updated.length - 1] = { ...updated[updated.length - 1], text: fullTextSoFar };
            return updated;
          });
        },
      });
    } catch (e) {
      setError("That message couldn't be sent. Retry?");
      setMessages((prev) => prev.slice(0, -1)); // drop the empty placeholder
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex h-screen bg-ink-900">
      <Sidebar documentCount={25} onNewConversation={startSession} />

      <main className="flex flex-1 flex-col">
        <div ref={scrollRef} className="flex-1 overflow-y-auto px-8 py-6">
          <div className="mx-auto flex max-w-2xl flex-col gap-4">
            {messages.length === 0 && !error && (
              <div className="mt-16 text-center">
                <h2 className="font-serif text-xl text-parchment-100">
                  Ask about your contracts
                </h2>
                <p className="mt-2 text-[14px] text-parchment-300">
                  Every answer is backed by the exact clause it came from.
                </p>
                <div className="mt-6 flex flex-wrap justify-center gap-2">
                  {SUGGESTED_QUERIES.map((q) => (
                    <button
                      key={q}
                      onClick={() => handleSend(q)}
                      className="rounded-full border border-ink-600 bg-ink-800 px-3.5 py-1.5 text-[13px] text-parchment-200 transition-colors hover:border-brass-500 hover:text-brass-400"
                    >
                      {q}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {messages.map((m, i) => (
              <ChatMessage key={i} role={m.role} text={m.text} sources={m.sources} />
            ))}

            {error && (
              <div className="rounded-md border border-burgundy-500 bg-ink-800 px-3.5 py-2.5 text-[13px] text-parchment-200">
                {error}
              </div>
            )}
          </div>
        </div>

        <div className="border-t border-ink-700 px-8 py-4">
          <div className="mx-auto flex max-w-2xl items-center gap-2">
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleSend()}
              placeholder="Ask a question about the contracts…"
              className="flex-1 rounded-full border border-ink-600 bg-ink-800 px-4 py-2.5 text-[14px] text-parchment-100 placeholder:text-parchment-300 focus:border-brass-500 focus:outline-none"
            />
            <button
              onClick={() => handleSend()}
              disabled={loading || !input.trim()}
              className="rounded-full bg-brass-500 px-4 py-2.5 text-[14px] font-medium text-ink-900 transition-opacity hover:bg-brass-400 disabled:opacity-40"
            >
              Send
            </button>
          </div>
        </div>
      </main>
    </div>
  );
}
