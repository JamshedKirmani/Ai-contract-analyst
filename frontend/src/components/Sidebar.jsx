export default function Sidebar({ documentCount, onNewConversation }) {
  return (
    <aside className="flex w-64 flex-shrink-0 flex-col border-r border-ink-700 bg-ink-900 px-5 py-6">
      <div className="mb-8">
        <h1 className="font-serif text-2xl font-medium text-parchment-100">
          Statute
        </h1>
        <p className="mt-1 text-[13px] text-parchment-300">
          Legal contract assistant
        </p>
      </div>

      <button
        onClick={onNewConversation}
        className="mb-6 rounded-md border border-ink-600 bg-ink-800 px-3 py-2 text-left text-[14px] text-parchment-100 transition-colors hover:border-brass-500"
      >
        + New conversation
      </button>

      <div className="mt-auto rounded-md border border-ink-700 bg-ink-800 px-3 py-3">
        <p className="font-mono text-[11px] text-brass-400">Knowledge base</p>
        <p className="mt-1 text-[13px] text-parchment-200">
          {documentCount} contracts indexed
        </p>
      </div>
    </aside>
  );
}
