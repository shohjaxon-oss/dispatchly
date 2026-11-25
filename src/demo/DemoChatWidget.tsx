import { useState } from 'react';
import { X, MessageSquare, Send } from 'lucide-react';
import { BrandLogo } from '../components/BrandLogo';

interface ChatMessage {
  id: string;
  sender: 'assistant' | 'user';
  text: string;
}

export function DemoChatWidget() {
  const [isOpen, setIsOpen] = useState(false);
  const [inputText, setInputText] = useState('');
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: 'init',
      sender: 'assistant',
      text: 'DEMO PREVIEW ONLY: Real AI dispatch assistant connects in Step 05/08.',
    },
  ]);

  const handleSend = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = inputText.trim();
    if (!trimmed) return;
    setMessages((prev) => [
      ...prev,
      { id: `${Date.now()}-u`, sender: 'user', text: trimmed },
      {
        id: `${Date.now()}-a`,
        sender: 'assistant',
        text: 'DEMO MODE: No live LLM or backend connected yet.',
      },
    ]);
    setInputText('');
  };

  return (
    <div className="fixed bottom-6 right-6 z-50 select-none">
      {isOpen ? (
        <div className="w-80 h-96 rounded-2xl bg-white dark:bg-[#111827] border border-slate-200 dark:border-slate-800 shadow-lg flex flex-col overflow-hidden animate-panel-in">
          <div className="px-4 py-3 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <BrandLogo size="sm" showText={false} />
              <span className="text-xs font-bold text-slate-900 dark:text-white">
                YOLBARS Demo Assistant
              </span>
            </div>
            <button
              onClick={() => setIsOpen(false)}
              className="p-1 text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 rounded-lg"
              aria-label="Close demo assistant"
            >
              <X size={15} />
            </button>
          </div>

          <div className="flex-1 overflow-y-auto p-3 space-y-2 text-xs">
            {messages.map((m) => (
              <div
                key={m.id}
                className={`p-2.5 rounded-xl max-w-[85%] ${
                  m.sender === 'user'
                    ? 'ml-auto bg-[#1D68FE] text-white'
                    : 'bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-200'
                }`}
              >
                {m.text}
              </div>
            ))}
          </div>

          <form
            onSubmit={handleSend}
            className="p-2.5 border-t border-slate-200 dark:border-slate-800 flex gap-2"
          >
            <input
              type="text"
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              placeholder="Demo message..."
              className="flex-1 text-xs px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 outline-none"
            />
            <button
              type="submit"
              disabled={!inputText.trim()}
              className="px-3 py-2 rounded-xl bg-[#1D68FE] text-white disabled:opacity-40"
              aria-label="Send message"
            >
              <Send size={13} />
            </button>
          </form>
        </div>
      ) : (
        <button
          onClick={() => setIsOpen(true)}
          className="w-12 h-12 rounded-full bg-[#1D68FE] hover:bg-[#1554D1] text-white flex items-center justify-center shadow-lg transition-colors"
          title="Open Demo Assistant"
        >
          <MessageSquare size={20} />
        </button>
      )}
    </div>
  );
}
