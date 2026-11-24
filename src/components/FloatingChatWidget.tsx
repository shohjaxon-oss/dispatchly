import { useState, useRef, useEffect } from 'react';
import {
  X,
  ChevronDown,
  ChevronRight,
  ArrowLeft,
  Send,
  Home,
  MessageSquare,
  HelpCircle,
  Megaphone,
  Sparkles,
  Truck,
  Calculator,
  Mail,
  ShieldCheck,
} from 'lucide-react';
import { NumeoLogo } from './NumeoLogo';

interface ChatMessage {
  id: string;
  sender: 'ai' | 'user';
  text: string;
  timestamp: string;
  actionSnippet?: {
    type: 'ratecon' | 'fmcsa' | 'calculation';
    title: string;
    content: string;
  };
}

export function FloatingChatWidget() {
  const [isOpen, setIsOpen] = useState(false);
  const [currentTab, setCurrentTab] = useState<'home' | 'messages' | 'help' | 'news'>('home');
  const [inConversation, setInConversation] = useState(false);

  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: '1',
      sender: 'ai',
      text: "Hello! I am your Numeo AI Dispatch Assistant. I can help you find high-paying loads, check broker credit & FMCSA safety, calculate deadhead & RPM profit, and generate automated counter-offer emails.",
      timestamp: 'Just now',
    },
  ]);
  const [inputText, setInputText] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    if (inConversation) {
      scrollToBottom();
    }
  }, [messages, inConversation, isTyping]);

  const handleSendMessage = (textToSend?: string) => {
    const text = textToSend || inputText.trim();
    if (!text) return;

    const userMsg: ChatMessage = {
      id: String(Date.now()),
      sender: 'user',
      text,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };

    setMessages((prev) => [...prev, userMsg]);
    if (!textToSend) setInputText('');
    setIsTyping(true);

    // Realistic intelligent AI Dispatcher response engine
    setTimeout(() => {
      let aiReply = "I received your request. Let me check the loadboard data and broker rate indexes.";
      let snippet: ChatMessage['actionSnippet'] = undefined;

      const lower = text.toLowerCase();

      if (lower.includes('calc') || lower.includes('rpm') || lower.includes('profit') || lower.includes('$')) {
        aiReply = "Here is the profitability breakdown for your dry van haul based on DAT market averages:";
        snippet = {
          type: 'calculation',
          title: 'Route Profitability Analysis',
          content: '• Total Miles: 832 mi (800 loaded + 32 deadhead)\n• Offered Rate: $2,600 ($3.12/mi)\n• Operating Cost: $1.85/mi ($1,539.20 total)\n• Estimated Fuel Surcharge: $410\n• Net Dispatcher/Carrier Profit: $1,060.80 (40.8% margin) — STRONG DEAL ✅',
        };
      } else if (lower.includes('broker') || lower.includes('email') || lower.includes('counter') || lower.includes('offer')) {
        aiReply = "Generated automated 1-click broker counter-offer email template:";
        snippet = {
          type: 'ratecon',
          title: 'Broker Negotiation Email Draft',
          content: 'Subject: Load Inquiry & Rate Offer - Chicago, IL to Dallas, TX\n\nHi Freight Operations,\n\nWe have a clean 53\' Dry Van empty and ready for immediate pickup in Chicago with an experienced driver (clean MVR, tracking enabled).\n\nGiven current outbound lane capacity, we can lock this load in right now for $2,750 all-in. Please reply with the rate confirmation or call me back at +1 (312) 555-0198.\n\nBest regards,\nNumeo AI Dispatch Team',
        };
      } else if (lower.includes('fmcsa') || lower.includes('safety') || lower.includes('credit') || lower.includes('tql') || lower.includes('broker check')) {
        aiReply = "FMCSA & Credit Check completed for target brokerage:";
        snippet = {
          type: 'fmcsa',
          title: 'FMCSA Safety & Factoring Check',
          content: '• Broker Name: Total Quality Logistics (TQL) / Nolan Transportation\n• Status: Active & Authorized Broker\n• Bond on file: $75,000 BMC-84 Active\n• Credit Score: 96/100 (A-Grade Factoring Approved)\n• Average Days to Pay: 18 Days\n• Chameleon Risk: 0% (Low Risk)',
        };
      } else if (lower.includes('uzbek') || lower.includes('salom') || lower.includes('qalay')) {
        aiReply = "Assalomu alaykum! Yo'lbars va Numeo AI Dispatch tizimiga xush kelibsiz. Yuklarni tahlil qilish, brokerlarga qarshi taklif xati yozish yoki haydovchi xarajatlarini hisoblashda yordam bera olaman. Qaysi yo'nalish bo'yicha yuk kerak?";
      } else if (lower.includes('load') || lower.includes('chicago') || lower.includes('dallas')) {
        aiReply = "Found 3 premium spot loads matching your criteria in the Midwest/Texas corridor. Showing top load from Arrive Logistics: Chicago, IL → Dallas, TX (920 mi) at $2,800 ($3.04/mi). Rate confirmation ready in Load Hub!";
      }

      setMessages((prev) => [
        ...prev,
        {
          id: String(Date.now() + 1),
          sender: 'ai',
          text: aiReply,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
          actionSnippet: snippet,
        },
      ]);
      setIsTyping(false);
    }, 700);
  };

  return (
    <div className="fixed bottom-6 right-6 z-50 select-none">
      {/* Expanded Popup Window */}
      {isOpen ? (
        <div className="flex flex-col items-end gap-3">
          {/* Main Container matching Image 3 */}
          <div className="w-[370px] sm:w-[390px] h-[550px] rounded-3xl bg-white shadow-2xl border border-slate-200/90 overflow-hidden flex flex-col transition-all duration-200">
            {/* Top Bar with Numeo Sparkle Logo & Close */}
            <div className="px-5 pt-4 pb-2 flex items-center justify-between bg-white border-b border-slate-100">
              <div className="flex items-center gap-1.5">
                <NumeoLogo size="sm" showText={false} />
                <Sparkles size={14} className="text-[#1D68FE] fill-[#1D68FE]" />
              </div>
              <button
                onClick={() => setIsOpen(false)}
                className="w-7 h-7 rounded-full flex items-center justify-center text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition-colors"
                title="Close"
              >
                <X size={16} />
              </button>
            </div>

            {/* TAB CONTENT: HOME (Image 3) */}
            {currentTab === 'home' && !inConversation && (
              <div className="flex-1 overflow-y-auto px-5 py-4 space-y-4 bg-white">
                {/* Welcome Heading */}
                <div className="space-y-1">
                  <h2 className="text-xl font-extrabold text-slate-900 tracking-tight leading-snug">
                    Welcome to Numeo
                  </h2>
                  <p className="text-sm font-bold text-slate-800 leading-snug">
                    Work faster. Search help or message us.
                  </p>
                </div>

                {/* Send Us A Message Card */}
                <div
                  onClick={() => setInConversation(true)}
                  className="rounded-2xl border border-slate-200 p-4 flex items-center justify-between hover:border-blue-400 hover:shadow-xs transition-all cursor-pointer bg-white group"
                >
                  <div className="space-y-0.5">
                    <h4 className="text-xs font-bold text-slate-900 group-hover:text-[#1D68FE] transition-colors">
                      Send us a message
                    </h4>
                    <p className="text-[11px] text-slate-500">
                      We typically reply in a few hours
                    </p>
                  </div>
                  <div className="w-6 h-6 rounded-full bg-blue-50 text-[#1D68FE] flex items-center justify-center group-hover:bg-[#1D68FE] group-hover:text-white transition-all">
                    <ChevronRight size={14} className="stroke-[3]" />
                  </div>
                </div>

                {/* AI Hub Just Got A Major Update Card */}
                <div
                  onClick={() => setInConversation(true)}
                  className="rounded-2xl border border-slate-200 overflow-hidden hover:border-slate-300 transition-all cursor-pointer bg-white shadow-2xs group"
                >
                  {/* Top Illustration Area */}
                  <div className="h-28 bg-[#F0F4FA] flex items-center justify-center relative overflow-hidden">
                    <div className="w-16 h-16 rounded-2xl bg-white/80 backdrop-blur-sm border border-blue-100 flex items-center justify-center shadow-xs group-hover:scale-105 transition-transform">
                      <NumeoLogo size="md" showText={false} />
                    </div>
                  </div>

                  {/* Bottom Text Area */}
                  <div className="p-4 flex items-start justify-between gap-3">
                    <div className="space-y-1">
                      <h4 className="text-xs font-bold text-slate-900">
                        AI Hub just got a major update
                      </h4>
                      <p className="text-[11px] text-slate-500 leading-relaxed line-clamp-2">
                        You can now type a prompt to search loads, negotiate rates, and move toward booking...
                      </p>
                    </div>
                    <div className="text-[#1D68FE] mt-1 shrink-0">
                      <ChevronRight size={16} />
                    </div>
                  </div>
                </div>
              </div>
            )}

            {/* TAB CONTENT: CONVERSATION / MESSAGES */}
            {(inConversation || currentTab === 'messages') && (
              <div className="flex-1 flex flex-col overflow-hidden bg-slate-50/50">
                {/* Conversation Header */}
                <div className="px-4 py-2.5 bg-white border-b border-slate-200 flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => {
                        setInConversation(false);
                        setCurrentTab('home');
                      }}
                      className="p-1 text-slate-500 hover:text-slate-900 rounded-lg hover:bg-slate-100"
                    >
                      <ArrowLeft size={16} />
                    </button>
                    <div>
                      <h4 className="text-xs font-bold text-slate-900 flex items-center gap-1.5">
                        Numeo AI Dispatcher
                        <span className="w-2 h-2 rounded-full bg-emerald-500 inline-block" />
                      </h4>
                      <p className="text-[10px] text-slate-400">Live Assistant · Fast Response</p>
                    </div>
                  </div>
                </div>

                {/* Messages List */}
                <div className="flex-1 overflow-y-auto p-4 space-y-3 text-xs">
                  {messages.map((m) => (
                    <div
                      key={m.id}
                      className={`flex flex-col ${m.sender === 'user' ? 'items-end' : 'items-start'}`}
                    >
                      <div
                        className={`max-w-[85%] p-3 rounded-2xl ${m.sender === 'user'
                            ? 'bg-[#1D68FE] text-white rounded-br-none'
                            : 'bg-white border border-slate-200/90 text-slate-800 rounded-bl-none shadow-xs'
                          }`}
                      >
                        <p className="whitespace-pre-line leading-relaxed">{m.text}</p>

                        {/* Optional interactive snippet */}
                        {m.actionSnippet && (
                          <div className="mt-2.5 p-2.5 rounded-xl bg-slate-50 border border-slate-200/80 text-[11px] text-slate-800 space-y-1 font-normal">
                            <div className="font-bold text-[#1D68FE] text-[10px] uppercase font-sans flex items-center gap-1">
                              {m.actionSnippet.type === 'calculation' && <Calculator size={12} />}
                              {m.actionSnippet.type === 'ratecon' && <Mail size={12} />}
                              {m.actionSnippet.type === 'fmcsa' && <ShieldCheck size={12} />}
                              {m.actionSnippet.title}
                            </div>
                            <pre className="whitespace-pre-wrap font-sans text-xs text-slate-700">
                              {m.actionSnippet.content}
                            </pre>
                          </div>
                        )}
                      </div>
                      <span className="text-[9px] text-slate-400 mt-1 px-1">{m.timestamp}</span>
                    </div>
                  ))}

                  {isTyping && (
                    <div className="flex items-center gap-1.5 text-xs text-slate-400 p-2">
                      <span className="w-2 h-2 rounded-full bg-slate-300 animate-bounce" />
                      <span className="w-2 h-2 rounded-full bg-slate-300 animate-bounce [animation-delay:0.2s]" />
                      <span className="w-2 h-2 rounded-full bg-slate-300 animate-bounce [animation-delay:0.4s]" />
                    </div>
                  )}

                  <div ref={messagesEndRef} />
                </div>

                {/* Quick Action Suggestion Chips */}
                <div className="p-2 bg-white border-t border-slate-100 flex items-center gap-1.5 overflow-x-auto scrollbar-none">
                  <button
                    onClick={() => handleSendMessage('Calculate RPM for $2,600 load, 832 miles')}
                    className="px-2.5 py-1 rounded-full bg-slate-100 hover:bg-blue-50 hover:text-blue-600 text-slate-600 text-[10px] font-semibold whitespace-nowrap transition-colors flex items-center gap-1"
                  >
                    <Calculator size={10} /> RPM Calc
                  </button>
                  <button
                    onClick={() => handleSendMessage('Draft counter-offer email for $2,750 rate')}
                    className="px-2.5 py-1 rounded-full bg-slate-100 hover:bg-blue-50 hover:text-blue-600 text-slate-600 text-[10px] font-semibold whitespace-nowrap transition-colors flex items-center gap-1"
                  >
                    <Mail size={10} /> Counter Offer
                  </button>
                  <button
                    onClick={() => handleSendMessage('Check TQL broker FMCSA credit & safety')}
                    className="px-2.5 py-1 rounded-full bg-slate-100 hover:bg-blue-50 hover:text-blue-600 text-slate-600 text-[10px] font-semibold whitespace-nowrap transition-colors flex items-center gap-1"
                  >
                    <ShieldCheck size={10} /> FMCSA Check
                  </button>
                </div>

                {/* Chat Input */}
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    handleSendMessage();
                  }}
                  className="p-3 bg-white border-t border-slate-200 flex gap-2"
                >
                  <input
                    type="text"
                    value={inputText}
                    onChange={(e) => setInputText(e.target.value)}
                    placeholder="Ask Numeo AI dispatch..."
                    className="flex-1 text-xs px-3 py-2 border border-slate-200 rounded-xl outline-none focus:border-[#1D68FE] focus:ring-1 focus:ring-blue-100 transition-all font-medium"
                  />
                  <button
                    type="submit"
                    disabled={!inputText.trim()}
                    className="w-9 h-9 rounded-xl bg-[#1D68FE] hover:bg-[#1554D1] disabled:opacity-40 text-white flex items-center justify-center transition-colors shadow-2xs shrink-0"
                  >
                    <Send size={14} />
                  </button>
                </form>
              </div>
            )}

            {/* TAB CONTENT: HELP */}
            {currentTab === 'help' && !inConversation && (
              <div className="flex-1 overflow-y-auto p-5 space-y-4 bg-white text-xs">
                <h3 className="text-sm font-bold text-slate-900">Knowledge & Help Center</h3>
                <div className="space-y-2">
                  {[
                    'How to connect DAT One with Numeo Extension',
                    'Configuring automated 1-click email templates',
                    'How Market Intel calculates median pay per mile',
                    'Understanding Chameleon Carrier alerts',
                    'Connecting Gmail & Outlook with SOC-2 encryption',
                  ].map((topic, i) => (
                    <div
                      key={i}
                      onClick={() => {
                        handleSendMessage(`Can you explain: ${topic}?`);
                        setInConversation(true);
                      }}
                      className="p-3 rounded-xl border border-slate-200/80 hover:border-blue-400 hover:bg-blue-50/20 transition-all cursor-pointer flex items-center justify-between"
                    >
                      <span className="font-semibold text-slate-700">{topic}</span>
                      <ChevronRight size={14} className="text-slate-400" />
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* TAB CONTENT: NEWS */}
            {currentTab === 'news' && !inConversation && (
              <div className="flex-1 overflow-y-auto p-5 space-y-4 bg-white text-xs">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-bold text-slate-900">Product Updates</h3>
                  <span className="px-2 py-0.5 rounded-full bg-blue-50 text-[#1D68FE] font-bold text-[10px]">
                    v2.4 Live
                  </span>
                </div>
                <div className="space-y-3">
                  <div className="p-3.5 rounded-2xl bg-slate-50 border border-slate-200 space-y-1.5">
                    <div className="flex items-center gap-1.5 text-[10px] font-bold text-blue-600">
                      <Truck size={12} />
                      NEW LOAD RADAR & MARKET INTEL
                    </div>
                    <p className="font-bold text-slate-900 text-xs">
                      Live US Freight Hexagonal Density Map
                    </p>
                    <p className="text-[11px] text-slate-500 leading-relaxed">
                      Now dispatchers can inspect median pay per mile across 2,602 areas across the United States.
                    </p>
                  </div>
                </div>
              </div>
            )}

            {/* Bottom 4-Tab Navigation (Matching Image 3) */}
            <div className="h-14 border-t border-slate-200 bg-white grid grid-cols-4 items-center shrink-0">
              <button
                onClick={() => {
                  setCurrentTab('home');
                  setInConversation(false);
                }}
                className={`flex flex-col items-center justify-center gap-1 h-full transition-colors ${currentTab === 'home' && !inConversation
                    ? 'text-[#1D68FE] font-bold'
                    : 'text-slate-400 hover:text-slate-700 font-medium'
                  }`}
              >
                <Home size={18} />
                <span className="text-[10px]">Home</span>
              </button>

              <button
                onClick={() => {
                  setCurrentTab('messages');
                  setInConversation(true);
                }}
                className={`flex flex-col items-center justify-center gap-1 h-full transition-colors ${currentTab === 'messages' || inConversation
                    ? 'text-[#1D68FE] font-bold'
                    : 'text-slate-400 hover:text-slate-700 font-medium'
                  }`}
              >
                <MessageSquare size={18} />
                <span className="text-[10px]">Messages</span>
              </button>

              <button
                onClick={() => {
                  setCurrentTab('help');
                  setInConversation(false);
                }}
                className={`flex flex-col items-center justify-center gap-1 h-full transition-colors ${currentTab === 'help' && !inConversation
                    ? 'text-[#1D68FE] font-bold'
                    : 'text-slate-400 hover:text-slate-700 font-medium'
                  }`}
              >
                <HelpCircle size={18} />
                <span className="text-[10px]">Help</span>
              </button>

              <button
                onClick={() => {
                  setCurrentTab('news');
                  setInConversation(false);
                }}
                className={`flex flex-col items-center justify-center gap-1 h-full transition-colors relative ${currentTab === 'news' && !inConversation
                    ? 'text-[#1D68FE] font-bold'
                    : 'text-slate-400 hover:text-slate-700 font-medium'
                  }`}
              >
                <div className="relative">
                  <Megaphone size={18} />
                  <span className="absolute -top-1 -right-1 w-2 h-2 rounded-full bg-red-500" />
                </div>
                <span className="text-[10px]">News</span>
              </button>
            </div>
          </div>

          {/* Blue Circular Close Button with Down Chevron (Image 3 bottom right) */}
          <button
            onClick={() => setIsOpen(false)}
            className="w-12 h-12 rounded-full bg-[#1D68FE] hover:bg-[#1554D1] text-white flex items-center justify-center shadow-lg transition-transform active:scale-95"
            title="Minimize"
          >
            <ChevronDown size={22} className="stroke-[2.5]" />
          </button>
        </div>
      ) : (
        /* Collapsed Floating Intercom Launcher Button (Image 3) */
        <button
          onClick={() => setIsOpen(true)}
          className="w-13 h-13 rounded-full bg-[#1D68FE] hover:bg-[#1554D1] text-white flex items-center justify-center shadow-xl transition-all duration-200 hover:scale-105 relative group p-3.5"
          title="Open Numeo Support & AI Chat"
        >
          {/* Intercom Smiley Icon */}
          <svg
            className="w-6 h-6 fill-white"
            viewBox="0 0 28 32"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
          >
            <path d="M14 0C6.268 0 0 6.268 0 14c0 2.502.66 4.847 1.815 6.877L.226 29.35a1.2 1.2 0 0 0 1.554 1.553l8.472-1.589A13.918 13.918 0 0 0 14 28c7.732 0 14-6.268 14-14S21.732 0 14 0zm0 21.5c-4.418 0-8-2.686-8-6s3.582-6 8-6 8 2.686 8 6-3.582 6-8 6z" />
          </svg>
          <span className="absolute -top-0.5 -right-0.5 w-3.5 h-3.5 rounded-full bg-red-500 border-2 border-white" />
        </button>
      )}
    </div>
  );
}
