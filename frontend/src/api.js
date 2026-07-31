const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

export async function createSession() {
  const res = await fetch(`${API_BASE}/sessions`, { method: "POST" });
  if (!res.ok) throw new Error("Couldn't start a session");
  const data = await res.json();
  return data.session_id;
}

export async function sendMessage(sessionId, message) {
  const res = await fetch(`${API_BASE}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, message }),
  });
  if (!res.ok) throw new Error("Message couldn't be sent");
  return res.json(); // { answer, sources }
}

const SOURCES_DELIMITER = "\x00SOURCES\x00";

/**
 * Streams a chat response token-by-token from /chat/stream.
 * onSources(sources) fires once, as soon as the source list is known
 * (before the first answer token). onToken(fullTextSoFar) fires on every
 * chunk with the accumulated answer text so far, so the caller can just
 * setMessages(...) with the latest value each time.
 */
export async function streamMessage(sessionId, message, { onSources, onToken }) {
  const res = await fetch(`${API_BASE}/chat/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, message }),
  });
  if (!res.ok || !res.body) throw new Error("Message couldn't be sent");

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let sourcesHandled = false;
  let answerSoFar = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    if (!sourcesHandled) {
      // Wait until both delimiter occurrences have arrived so we don't
      // split a partial chunk mid-JSON.
      const firstIdx = buffer.indexOf(SOURCES_DELIMITER);
      const secondIdx = buffer.indexOf(SOURCES_DELIMITER, firstIdx + SOURCES_DELIMITER.length);
      if (firstIdx !== -1 && secondIdx !== -1) {
        const sourcesJson = buffer.slice(firstIdx + SOURCES_DELIMITER.length, secondIdx);
        onSources(JSON.parse(sourcesJson));
        buffer = buffer.slice(secondIdx + SOURCES_DELIMITER.length);
        sourcesHandled = true;
      } else {
        continue; // still waiting for the full sources block
      }
    }

    if (buffer) {
      answerSoFar += buffer;
      buffer = "";
      onToken(answerSoFar);
    }
  }
}