import { useEffect, useRef, useState } from 'react';
import { useChat } from '@ai-sdk/react';
import { DefaultChatTransport } from 'ai';
import './App.css';

type ToolPart = {
  type: string;
  toolCallId?: string;
  state?: string;
  input?: unknown;
  output?: unknown;
};

const SUGGESTIONS = [
  "What's the weather in Tokyo?",
  'What time is it in Europe/London?',
  'What is 25 × 4?',
  'Weather in Paris and 12 × 7?',
];

export default function App() {
  const { messages, sendMessage, status, stop, error } = useChat({
    transport: new DefaultChatTransport({
      api: 'http://localhost:8000/api/chat',
    }),
  });
  const [input, setInput] = useState('');
  const scrollRef = useRef<HTMLDivElement>(null);

  const isBusy = status === 'submitted' || status === 'streaming';

  useEffect(() => {
    scrollRef.current?.scrollTo({
      top: scrollRef.current.scrollHeight,
      behavior: 'smooth',
    });
  }, [messages, status]);

  const submit = (text: string) => {
    if (!text.trim() || isBusy) return;
    sendMessage({ text });
    setInput('');
  };

  return (
    <div className="app">
      <header className="header">
        <div className="logo-dot" />
        <div>
          <div className="title">Agent Framework × AI SDK</div>
          <div className="subtitle">
            Microsoft Agent Framework (Python) ↔ Vercel <code>useChat</code>
          </div>
        </div>
      </header>

      <main className="messages" ref={scrollRef}>
        {messages.length === 0 && (
          <div className="empty">
            <div className="empty-title">Ask anything</div>
            <div className="empty-sub">
              The agent has tools for weather, time, and arithmetic.
            </div>
            <div className="suggestions">
              {SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  type="button"
                  className="suggestion"
                  onClick={() => submit(s)}
                  disabled={isBusy}
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m) => (
          <Message key={m.id} message={m} />
        ))}

        {status === 'submitted' && (
          <div className="row assistant">
            <Avatar role="assistant" />
            <div className="bubble assistant typing">
              <span className="dot" />
              <span className="dot" />
              <span className="dot" />
            </div>
          </div>
        )}

        {error && (
          <div className="row assistant">
            <Avatar role="assistant" />
            <div className="bubble error">Something went wrong. Try again.</div>
          </div>
        )}
      </main>

      <form
        className="composer"
        onSubmit={(e) => {
          e.preventDefault();
          submit(input);
        }}
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Message the agent…"
          autoFocus
        />
        {isBusy ? (
          <button type="button" className="btn stop" onClick={() => stop()}>
            Stop
          </button>
        ) : (
          <button type="submit" className="btn send" disabled={!input.trim()}>
            <SendIcon />
          </button>
        )}
      </form>
    </div>
  );
}

function Message({ message }: { message: { id: string; role: string; parts: unknown[] } }) {
  const isUser = message.role === 'user';
  return (
    <div className={`row ${isUser ? 'user' : 'assistant'}`}>
      {!isUser && <Avatar role="assistant" />}
      <div className={`bubble ${isUser ? 'user' : 'assistant'}`}>
        {(message.parts as Array<Record<string, unknown>>).map((part, i) => {
          const type = part.type as string;
          if (type === 'text') {
            return (
              <span key={i} className="text">
                {String(part.text ?? '')}
              </span>
            );
          }
          if (typeof type === 'string' && type.startsWith('tool-')) {
            return <ToolCard key={i} part={part as unknown as ToolPart} />;
          }
          return null;
        })}
      </div>
      {isUser && <Avatar role="user" />}
    </div>
  );
}

function ToolCard({ part }: { part: ToolPart }) {
  const toolName = (part.type ?? '').replace(/^tool-/, '');
  const done = part.state === 'output-available';
  return (
    <div className={`tool ${done ? 'done' : 'pending'}`}>
      <div className="tool-head">
        <span className={`tool-status ${done ? 'ok' : ''}`}>
          {done ? '✓' : <Spinner />}
        </span>
        <code className="tool-name">{toolName}</code>
        <span className="tool-state">{done ? 'completed' : 'running…'}</span>
      </div>
      {part.input != null && (
        <details className="tool-io" open>
          <summary>input</summary>
          <pre>{JSON.stringify(part.input, null, 2)}</pre>
        </details>
      )}
      {part.output != null && (
        <details className="tool-io" open>
          <summary>output</summary>
          <pre>
            {typeof part.output === 'string'
              ? part.output
              : JSON.stringify(part.output, null, 2)}
          </pre>
        </details>
      )}
    </div>
  );
}

function Avatar({ role }: { role: 'user' | 'assistant' }) {
  return <div className={`avatar ${role}`}>{role === 'user' ? 'You' : 'AI'}</div>;
}

function Spinner() {
  return <span className="spinner" aria-hidden />;
}

function SendIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M22 2L11 13" />
      <path d="M22 2l-7 20-4-9-9-4 20-7z" />
    </svg>
  );
}
