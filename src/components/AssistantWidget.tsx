import { useState } from 'react';
import { MessageSquare, Send, X, ThumbsUp, ThumbsDown, Eye, Link2 } from 'lucide-react';
import { toast } from 'sonner';
import {
  sendAssistantFeedback,
  sendAssistantMessage,
  type AssistantCitation,
  type AssistantToolTrace,
} from '../api/assistant';
import { type NavTab } from './Sidebar';

interface ChatTurn {
  id: string;
  sender: 'user' | 'assistant';
  text: string;
  citations?: AssistantCitation[];
  lookedAt?: AssistantToolTrace[];
  disclaimer?: string;
}

interface Props {
  onNavigate?: (tab: NavTab) => void;
}

export function AssistantWidget({ onNavigate }: Props) {
  const [isOpen, setIsOpen] = useState(false);
  const [sessionId, setSessionId] = useState<string | undefined>(undefined);
  const [inputText, setInputText] = useState('');
  const [sending, setSending] = useState(false);
  const [turns, setTurns] = useState<ChatTurn[]>([
    {
      id: 'welcome',
      sender: 'assistant',
      text: 'Ask about tenant loads, drivers, broker scorecards, lane stats, or profit math. Every answer cites verified records or states when data is unavailable.',
      disclaimer: 'Read-only grounded assistant. HOS compliance is not evaluated.',
    },
  ]);

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = inputText.trim();
    if (!trimmed || sending) return;

    setTurns((prev) => [...prev, { id: `${Date.now()}-u`, sender: 'user', text: trimmed }]);
    setInputText('');
    setSending(true);

    try {
      const reply = await sendAssistantMessage(trimmed, sessionId);
      setSessionId(reply.session_id);
      setTurns((prev) => [
        ...prev,
        {
          id: `${Date.now()}-a`,
          sender: 'assistant',
          text: reply.answer,
          citations: reply.citations,
          lookedAt: reply.looked_at,
          disclaimer: reply.disclaimer,
        },
      ]);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Assistant request failed';
      toast.error(msg);
      setTurns((prev) => [
        ...prev,
        { id: `${Date.now()}-e`, sender: 'assistant', text: msg },
      ]);
    } finally {
      setSending(false);
    }
  };

  const handleFeedback = async (idx: number, rating: 'up' | 'down') => {
    if (!sessionId) return;
    try {
      await sendAssistantFeedback(sessionId, idx, rating);
      toast.success('Feedback recorded');
    } catch (err: unknown) {
      toast.error(err instanceof Error ? err.message : 'Feedback failed');
    }
  };

  return (
    <div className="fixed bottom-6 right-6 z-40 select-none">
      {isOpen ? (
        <div className="w-96 h-[30rem] rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-ink)] flex flex-col overflow-hidden">
          <div className="px-4 py-3 border-b border-[var(--color-border)] flex items-center justify-between">
            <div>
              <div className="text-xs font-bold">Dispatchly Grounded Assistant</div>
              <div className="text-[10px] text-[var(--color-grey)]">
                Tenant-scoped • Read-only + Drafts only
              </div>
            </div>
            <button
              type="button"
              onClick={() => setIsOpen(false)}
              className="p-1 text-[var(--color-grey)] hover:text-[var(--color-ink)]"
              aria-label="Close assistant"
            >
              <X size={15} />
            </button>
          </div>

          <div className="flex-1 overflow-y-auto p-3 space-y-3 text-xs">
            {turns.map((turn, idx) => (
              <div
                key={turn.id}
                className={`p-2.5 rounded-lg border border-[var(--color-border)] space-y-1.5 ${
                  turn.sender === 'user'
                    ? 'ml-8 bg-[var(--color-ink)] text-[var(--color-bg)]'
                    : 'mr-4 bg-[var(--color-bg-sub)] text-[var(--color-ink)]'
                }`}
              >
                <div>{turn.text}</div>

                {turn.lookedAt && turn.lookedAt.length > 0 && (
                  <div className="text-[10px] text-[var(--color-grey)] flex items-center gap-1 flex-wrap pt-1 border-t border-[var(--color-border)]">
                    <Eye size={11} />
                    <span>Looked at: {turn.lookedAt.map((t) => `${t.tool_name}(${t.record_count})`).join(', ')}</span>
                  </div>
                )}

                {turn.citations && turn.citations.length > 0 && (
                  <div className="flex flex-wrap gap-1 pt-1">
                    {turn.citations.map((c) => (
                      <button
                        key={`${c.entity_type}-${c.entity_id}`}
                        type="button"
                        onClick={() => onNavigate && onNavigate(c.target_tab as NavTab)}
                        className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded-lg border border-[var(--color-border)] text-[10px] hover:border-[var(--color-ink)]"
                      >
                        <Link2 size={10} />
                        <span>{c.label}</span>
                      </button>
                    ))}
                  </div>
                )}

                {turn.sender === 'assistant' && turn.id !== 'welcome' && (
                  <div className="flex items-center justify-between pt-1 text-[10px] text-[var(--color-grey)]">
                    <span>{turn.disclaimer || 'Grounded response'}</span>
                    <div className="flex items-center gap-1.5">
                      <button
                        type="button"
                        onClick={() => handleFeedback(idx, 'up')}
                        className="hover:text-[var(--color-ink)]"
                        title="Helpful"
                      >
                        <ThumbsUp size={11} />
                      </button>
                      <button
                        type="button"
                        onClick={() => handleFeedback(idx, 'down')}
                        className="hover:text-[var(--color-ink)]"
                        title="Not helpful"
                      >
                        <ThumbsDown size={11} />
                      </button>
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>

          <form
            onSubmit={handleSend}
            className="p-2.5 border-t border-[var(--color-border)] flex gap-2 bg-[var(--color-bg)]"
          >
            <input
              type="text"
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              placeholder="Ask about loads, drivers, brokers..."
              className="flex-1 text-xs px-3 py-1.5 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] outline-none"
            />
            <button
              type="submit"
              disabled={sending || !inputText.trim()}
              className="px-3 py-1.5 rounded-lg bg-[var(--color-ink)] text-[var(--color-bg)] disabled:opacity-40"
              aria-label="Send message"
            >
              <Send size={13} />
            </button>
          </form>
        </div>
      ) : (
        <button
          type="button"
          onClick={() => setIsOpen(true)}
          className="w-12 h-12 rounded-full bg-[var(--color-ink)] text-[var(--color-bg)] flex items-center justify-center transition-opacity hover:opacity-80"
          title="Open Grounded Assistant"
        >
          <MessageSquare size={20} />
        </button>
      )}
    </div>
  );
}
