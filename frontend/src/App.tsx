import { useState } from 'react';
import { useChat } from '@ai-sdk/react';
import { DefaultChatTransport } from 'ai';
import './App.css';

export default function App() {
  const { messages, sendMessage, status, stop, error } = useChat({
    transport: new DefaultChatTransport({
      api: 'http://localhost:8000/api/chat',
    }),
  });
  const [input, setInput] = useState('');

  const isBusy = status === 'submitted' || status === 'streaming';

  return (
    <div className="chat">
      <h1>Agent Framework × AI SDK</h1>
      <p className="subtitle">
        Python backend (Microsoft Agent Framework + Azure OpenAI) ↔ <code>useChat</code>
      </p>

      <div className="messages">
        {messages.map((m) => (
          <div key={m.id} className={`msg ${m.role}`}>
            <strong>{m.role === 'user' ? 'You' : 'AI'}:</strong>{' '}
            {m.parts.map((part, i) => {
              if (part.type === 'text') {
                return <span key={i}>{part.text}</span>;
              }
              if (typeof part.type === 'string' && part.type.startsWith('tool-')) {
                const p = part as unknown as {
                  type: string;
                  toolCallId?: string;
                  state?: string;
                  input?: unknown;
                  output?: unknown;
                };
                const toolName = p.type.replace(/^tool-/, '');
                const done = p.state === 'output-available';
                return (
                  <div key={i} className="tool">
                    <div className="tool-header">
                      <span className="tool-badge">{done ? '✓' : '⚙'}</span>
                      <code>{toolName}</code>
                      {!done && <span className="tool-pending">running…</span>}
                    </div>
                    {p.input != null && (
                      <pre className="tool-io">
                        input: {JSON.stringify(p.input, null, 2)}
                      </pre>
                    )}
                    {p.output != null && (
                      <pre className="tool-io">
                        output: {typeof p.output === 'string'
                          ? p.output
                          : JSON.stringify(p.output, null, 2)}
                      </pre>
                    )}
                  </div>
                );
              }
              return null;
            })}
          </div>
        ))}
        {status === 'submitted' && <div className="msg assistant">…</div>}
        {error && <div className="msg error">An error occurred.</div>}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (!input.trim()) return;
          sendMessage({ text: input });
          setInput('');
        }}
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Say something..."
          disabled={isBusy}
        />
        {isBusy ? (
          <button type="button" onClick={() => stop()}>
            Stop
          </button>
        ) : (
          <button type="submit" disabled={!input.trim()}>
            Send
          </button>
        )}
      </form>
    </div>
  );
}
