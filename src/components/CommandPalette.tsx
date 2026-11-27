import React, { useState, useEffect, useRef, useMemo, useCallback } from 'react';
import {
  Search,
  X,
  Truck,
  Building2,
  Users,
  MessageSquare,
  FileText,
  CornerDownLeft,
  ArrowRight,
  ShieldAlert,
} from 'lucide-react';
import { searchGlobal, type SearchResultItem, type SearchGroupedResponse } from '../api/search';
import { useDebounce } from '../lib/debounce';
import { type NavTab } from './Sidebar';

interface PaletteItem {
  id: string;
  title: string;
  subtitle: string;
  type: 'action' | 'result';
  tab: NavTab;
  raw?: SearchResultItem;
}

interface CommandPaletteProps {
  isOpen: boolean;
  onClose: () => void;
  onNavigate: (tab: NavTab) => void;
}

interface QuickAction {
  id: string;
  title: string;
  subtitle: string;
  tab: NavTab;
  category: 'Navigation';
}

const QUICK_ACTIONS: QuickAction[] = [
  { id: 'qa-inbox', title: 'Open Ingestion Inbox', subtitle: 'View rate confirmations and incoming emails', tab: 'inbox', category: 'Navigation' },
  { id: 'qa-loads', title: 'Open Load Hub', subtitle: 'Manage active, assigned, and completed loads', tab: 'load-hub', category: 'Navigation' },
  { id: 'qa-radar', title: 'Open Load Radar', subtitle: 'Explore incoming load matches and rate heatmaps', tab: 'load-radar', category: 'Navigation' },
  { id: 'qa-ai', title: 'Open AI Dispatch Hub', subtitle: 'AI negotiation, parsing, and load analysis', tab: 'ai-hub', category: 'Navigation' },
  { id: 'qa-market', title: 'Open Market Intel', subtitle: 'Tenant historical lane rates and market insights', tab: 'market-intel', category: 'Navigation' },
  { id: 'qa-billing', title: 'Open Billing & Invoicing', subtitle: 'Invoices, factoring packets, and payment tracking', tab: 'billing', category: 'Navigation' },
  { id: 'qa-onboarding', title: 'Carrier Onboarding', subtitle: 'Setup carrier compliance and equipment', tab: 'onboarding', category: 'Navigation' },
  { id: 'qa-settings', title: 'System Settings', subtitle: 'Tenant settings, integrations, and preferences', tab: 'settings', category: 'Navigation' },
];

export function CommandPalette({ isOpen, onClose, onNavigate }: CommandPaletteProps) {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<SearchGroupedResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedIndex, setSelectedIndex] = useState(0);

  const inputRef = useRef<HTMLInputElement>(null);
  const listRef = useRef<HTMLDivElement>(null);

  // Focus input when modal opens
  useEffect(() => {
    if (isOpen) {
      setQuery('');
      setResults(null);
      setError(null);
      setSelectedIndex(0);
      requestAnimationFrame(() => {
        inputRef.current?.focus();
      });
    }
  }, [isOpen]);

  // Global keydown listener for Cmd+K / Ctrl+K and ESC
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        if (isOpen) {
          onClose();
        }
      } else if (e.key === 'Escape' && isOpen) {
        e.preventDefault();
        onClose();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, onClose]);

  const debouncedQuery = useDebounce(query.trim(), 200);

  // Search execution driven by debouncedQuery
  useEffect(() => {
    if (!isOpen) return;
    if (!debouncedQuery) {
      setResults(null);
      setLoading(false);
      setError(null);
      setSelectedIndex(0);
      return;
    }

    setLoading(true);
    setError(null);

    let cancelled = false;

    searchGlobal(debouncedQuery, undefined, 8)
      .then((res) => {
        if (!cancelled) {
          setResults(res);
          setSelectedIndex(0);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          const message = err instanceof Error ? err.message : 'Search request failed';
          setError(message);
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [debouncedQuery, isOpen]);

  // Flatten active items for keyboard navigation
  const flatItems: PaletteItem[] = useMemo(() => {
    if (!query.trim() || !results) {
      return QUICK_ACTIONS.map((qa): PaletteItem => ({
        id: qa.id,
        title: qa.title,
        subtitle: qa.subtitle,
        type: 'action',
        tab: qa.tab,
      }));
    }

    const items: PaletteItem[] = [];

    const order: Array<keyof SearchGroupedResponse['groups']> = [
      'loads',
      'brokers',
      'carriers',
      'drivers',
      'messages',
      'documents',
    ];

    for (const groupKey of order) {
      const groupItems = results.groups[groupKey] || [];
      for (const item of groupItems) {
        items.push({
          id: `${item.entity_type}-${item.id}`,
          title: item.title,
          subtitle: item.subtitle,
          type: 'result',
          tab: (item.target_tab as NavTab) || 'load-hub',
          raw: item,
        });
      }
    }

    return items;
  }, [query, results]);

  const handleSelect = useCallback(
    (index: number) => {
      const item = flatItems[index];
      if (!item) return;
      onNavigate(item.tab);
      onClose();
    },
    [flatItems, onNavigate, onClose]
  );

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (flatItems.length === 0) return;

    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setSelectedIndex((prev) => (prev + 1) % flatItems.length);
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setSelectedIndex((prev) => (prev - 1 + flatItems.length) % flatItems.length);
    } else if (e.key === 'Enter') {
      e.preventDefault();
      handleSelect(selectedIndex);
    }
  };

  if (!isOpen) return null;

  const getEntityIcon = (type: string) => {
    switch (type) {
      case 'load':
        return <Truck className="w-4 h-4 text-[var(--color-grey)]" />;
      case 'broker':
        return <Building2 className="w-4 h-4 text-[var(--color-grey)]" />;
      case 'carrier':
      case 'driver':
        return <Users className="w-4 h-4 text-[var(--color-grey)]" />;
      case 'message':
        return <MessageSquare className="w-4 h-4 text-[var(--color-grey)]" />;
      case 'document':
        return <FileText className="w-4 h-4 text-[var(--color-grey)]" />;
      default:
        return <ArrowRight className="w-4 h-4 text-[var(--color-grey)]" />;
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center pt-16 sm:pt-24 px-4 bg-black/40"
      onClick={onClose}
    >
      <div
        className="w-full max-w-2xl bg-[var(--color-bg)] text-[var(--color-ink)] border border-[var(--color-grey)] rounded flex flex-col overflow-hidden"
        onClick={(e) => e.stopPropagation()}
        onKeyDown={handleKeyDown}
      >
        {/* Search Input Bar */}
        <div className="flex items-center px-4 py-3 border-b border-[var(--color-grey)] gap-3 bg-[var(--color-bg)]">
          <Search className="w-5 h-5 text-[var(--color-grey)] flex-shrink-0" />
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search loads, brokers, MC#, drivers, documents, messages..."
            className="flex-1 bg-transparent border-0 outline-none text-[var(--color-ink)] placeholder-[var(--color-grey)] text-sm"
          />
          {query && (
            <button
              onClick={() => setQuery('')}
              className="p-1 hover:text-[var(--color-ink)] text-[var(--color-grey)] transition-colors"
              title="Clear input"
            >
              <X className="w-4 h-4" />
            </button>
          )}
          <span className="text-[11px] font-mono text-[var(--color-grey)] border border-[var(--color-grey)] px-1.5 py-0.5 rounded">
            ESC
          </span>
        </div>

        {/* Loading Progress Indicator (No spinner rule) */}
        {loading && (
          <div className="h-0.5 w-full bg-[var(--color-bg-sub)] overflow-hidden">
            <div className="h-full bg-[var(--color-ink)] opacity-60 w-1/3 animate-pulse" />
          </div>
        )}

        {/* Results Container */}
        <div ref={listRef} className="max-h-[60vh] overflow-y-auto p-2 space-y-1">
          {error && (
            <div className="p-3 text-xs border border-[var(--color-grey)] bg-[var(--color-bg-sub)] flex items-center gap-2">
              <ShieldAlert className="w-4 h-4 text-[var(--color-grey)] flex-shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {!query.trim() && (
            <div>
              <div className="px-3 py-1.5 text-[11px] font-semibold text-[var(--color-grey)] uppercase tracking-wider">
                Quick Navigation
              </div>
              {QUICK_ACTIONS.map((action, idx) => {
                const isSelected = selectedIndex === idx;
                return (
                  <button
                    key={action.id}
                    onClick={() => handleSelect(idx)}
                    onMouseEnter={() => setSelectedIndex(idx)}
                    className={`w-full flex items-center justify-between px-3 py-2 text-left text-xs transition-colors rounded ${
                      isSelected
                        ? 'bg-[var(--color-ink)] text-[var(--color-bg)]'
                        : 'hover:bg-[var(--color-bg-sub)] text-[var(--color-ink)]'
                    }`}
                  >
                    <div className="flex items-center gap-3 min-w-0">
                      <ArrowRight
                        className={`w-4 h-4 flex-shrink-0 ${
                          isSelected ? 'text-[var(--color-bg)]' : 'text-[var(--color-grey)]'
                        }`}
                      />
                      <div className="min-w-0 truncate">
                        <div className="font-medium truncate">{action.title}</div>
                        <div
                          className={`text-[11px] truncate ${
                            isSelected ? 'text-[var(--color-bg)] opacity-80' : 'text-[var(--color-grey)]'
                          }`}
                        >
                          {action.subtitle}
                        </div>
                      </div>
                    </div>
                    {isSelected && (
                      <CornerDownLeft className="w-3.5 h-3.5 flex-shrink-0 opacity-70 ml-2" />
                    )}
                  </button>
                );
              })}
            </div>
          )}

          {query.trim() && results && flatItems.length === 0 && !loading && (
            <div className="py-8 text-center text-xs text-[var(--color-grey)]">
              No matching records found for &ldquo;{query}&rdquo;
            </div>
          )}

          {query.trim() && results && flatItems.length > 0 && (
            <div>
              {results.groups.loads.length > 0 && (
                <div className="mb-2">
                  <div className="px-3 py-1 text-[11px] font-semibold text-[var(--color-grey)] uppercase tracking-wider">
                    Loads ({results.groups.loads.length})
                  </div>
                  {results.groups.loads.map((load) => {
                    const itemIdx = flatItems.findIndex(
                      (f) => f.id === `load-${load.id}`
                    );
                    const isSelected = selectedIndex === itemIdx;
                    return (
                      <button
                        key={`load-${load.id}`}
                        onClick={() => handleSelect(itemIdx)}
                        onMouseEnter={() => setSelectedIndex(itemIdx)}
                        className={`w-full flex items-center justify-between px-3 py-2 text-left text-xs transition-colors rounded ${
                          isSelected
                            ? 'bg-[var(--color-ink)] text-[var(--color-bg)]'
                            : 'hover:bg-[var(--color-bg-sub)] text-[var(--color-ink)]'
                        }`}
                      >
                        <div className="flex items-center gap-3 min-w-0">
                          {getEntityIcon('load')}
                          <div className="min-w-0 truncate">
                            <div className="font-medium truncate">{load.title}</div>
                            <div
                              className={`text-[11px] truncate ${
                                isSelected ? 'text-[var(--color-bg)] opacity-80' : 'text-[var(--color-grey)]'
                              }`}
                            >
                              {load.subtitle}
                            </div>
                          </div>
                        </div>
                        {isSelected && (
                          <CornerDownLeft className="w-3.5 h-3.5 flex-shrink-0 opacity-70 ml-2" />
                        )}
                      </button>
                    );
                  })}
                </div>
              )}

              {results.groups.brokers.length > 0 && (
                <div className="mb-2">
                  <div className="px-3 py-1 text-[11px] font-semibold text-[var(--color-grey)] uppercase tracking-wider">
                    Brokers ({results.groups.brokers.length})
                  </div>
                  {results.groups.brokers.map((broker) => {
                    const itemIdx = flatItems.findIndex(
                      (f) => f.id === `broker-${broker.id}`
                    );
                    const isSelected = selectedIndex === itemIdx;
                    return (
                      <button
                        key={`broker-${broker.id}`}
                        onClick={() => handleSelect(itemIdx)}
                        onMouseEnter={() => setSelectedIndex(itemIdx)}
                        className={`w-full flex items-center justify-between px-3 py-2 text-left text-xs transition-colors rounded ${
                          isSelected
                            ? 'bg-[var(--color-ink)] text-[var(--color-bg)]'
                            : 'hover:bg-[var(--color-bg-sub)] text-[var(--color-ink)]'
                        }`}
                      >
                        <div className="flex items-center gap-3 min-w-0">
                          {getEntityIcon('broker')}
                          <div className="min-w-0 truncate">
                            <div className="font-medium truncate">{broker.title}</div>
                            <div
                              className={`text-[11px] truncate ${
                                isSelected ? 'text-[var(--color-bg)] opacity-80' : 'text-[var(--color-grey)]'
                              }`}
                            >
                              {broker.subtitle}
                            </div>
                          </div>
                        </div>
                        {isSelected && (
                          <CornerDownLeft className="w-3.5 h-3.5 flex-shrink-0 opacity-70 ml-2" />
                        )}
                      </button>
                    );
                  })}
                </div>
              )}

              {results.groups.carriers.length > 0 && (
                <div className="mb-2">
                  <div className="px-3 py-1 text-[11px] font-semibold text-[var(--color-grey)] uppercase tracking-wider">
                    Carriers ({results.groups.carriers.length})
                  </div>
                  {results.groups.carriers.map((carrier) => {
                    const itemIdx = flatItems.findIndex(
                      (f) => f.id === `carrier-${carrier.id}`
                    );
                    const isSelected = selectedIndex === itemIdx;
                    return (
                      <button
                        key={`carrier-${carrier.id}`}
                        onClick={() => handleSelect(itemIdx)}
                        onMouseEnter={() => setSelectedIndex(itemIdx)}
                        className={`w-full flex items-center justify-between px-3 py-2 text-left text-xs transition-colors rounded ${
                          isSelected
                            ? 'bg-[var(--color-ink)] text-[var(--color-bg)]'
                            : 'hover:bg-[var(--color-bg-sub)] text-[var(--color-ink)]'
                        }`}
                      >
                        <div className="flex items-center gap-3 min-w-0">
                          {getEntityIcon('carrier')}
                          <div className="min-w-0 truncate">
                            <div className="font-medium truncate">{carrier.title}</div>
                            <div
                              className={`text-[11px] truncate ${
                                isSelected ? 'text-[var(--color-bg)] opacity-80' : 'text-[var(--color-grey)]'
                              }`}
                            >
                              {carrier.subtitle}
                            </div>
                          </div>
                        </div>
                        {isSelected && (
                          <CornerDownLeft className="w-3.5 h-3.5 flex-shrink-0 opacity-70 ml-2" />
                        )}
                      </button>
                    );
                  })}
                </div>
              )}

              {results.groups.drivers.length > 0 && (
                <div className="mb-2">
                  <div className="px-3 py-1 text-[11px] font-semibold text-[var(--color-grey)] uppercase tracking-wider">
                    Drivers ({results.groups.drivers.length})
                  </div>
                  {results.groups.drivers.map((driver) => {
                    const itemIdx = flatItems.findIndex(
                      (f) => f.id === `driver-${driver.id}`
                    );
                    const isSelected = selectedIndex === itemIdx;
                    return (
                      <button
                        key={`driver-${driver.id}`}
                        onClick={() => handleSelect(itemIdx)}
                        onMouseEnter={() => setSelectedIndex(itemIdx)}
                        className={`w-full flex items-center justify-between px-3 py-2 text-left text-xs transition-colors rounded ${
                          isSelected
                            ? 'bg-[var(--color-ink)] text-[var(--color-bg)]'
                            : 'hover:bg-[var(--color-bg-sub)] text-[var(--color-ink)]'
                        }`}
                      >
                        <div className="flex items-center gap-3 min-w-0">
                          {getEntityIcon('driver')}
                          <div className="min-w-0 truncate">
                            <div className="font-medium truncate">{driver.title}</div>
                            <div
                              className={`text-[11px] truncate ${
                                isSelected ? 'text-[var(--color-bg)] opacity-80' : 'text-[var(--color-grey)]'
                              }`}
                            >
                              {driver.subtitle}
                            </div>
                          </div>
                        </div>
                        {isSelected && (
                          <CornerDownLeft className="w-3.5 h-3.5 flex-shrink-0 opacity-70 ml-2" />
                        )}
                      </button>
                    );
                  })}
                </div>
              )}

              {results.groups.messages.length > 0 && (
                <div className="mb-2">
                  <div className="px-3 py-1 text-[11px] font-semibold text-[var(--color-grey)] uppercase tracking-wider">
                    Messages ({results.groups.messages.length})
                  </div>
                  {results.groups.messages.map((msg) => {
                    const itemIdx = flatItems.findIndex(
                      (f) => f.id === `message-${msg.id}`
                    );
                    const isSelected = selectedIndex === itemIdx;
                    return (
                      <button
                        key={`message-${msg.id}`}
                        onClick={() => handleSelect(itemIdx)}
                        onMouseEnter={() => setSelectedIndex(itemIdx)}
                        className={`w-full flex items-center justify-between px-3 py-2 text-left text-xs transition-colors rounded ${
                          isSelected
                            ? 'bg-[var(--color-ink)] text-[var(--color-bg)]'
                            : 'hover:bg-[var(--color-bg-sub)] text-[var(--color-ink)]'
                        }`}
                      >
                        <div className="flex items-center gap-3 min-w-0">
                          {getEntityIcon('message')}
                          <div className="min-w-0 truncate">
                            <div className="font-medium truncate">{msg.title}</div>
                            <div
                              className={`text-[11px] truncate ${
                                isSelected ? 'text-[var(--color-bg)] opacity-80' : 'text-[var(--color-grey)]'
                              }`}
                            >
                              {msg.subtitle}
                            </div>
                          </div>
                        </div>
                        {isSelected && (
                          <CornerDownLeft className="w-3.5 h-3.5 flex-shrink-0 opacity-70 ml-2" />
                        )}
                      </button>
                    );
                  })}
                </div>
              )}

              {results.groups.documents.length > 0 && (
                <div className="mb-2">
                  <div className="px-3 py-1 text-[11px] font-semibold text-[var(--color-grey)] uppercase tracking-wider">
                    Documents ({results.groups.documents.length})
                  </div>
                  {results.groups.documents.map((doc) => {
                    const itemIdx = flatItems.findIndex(
                      (f) => f.id === `document-${doc.id}`
                    );
                    const isSelected = selectedIndex === itemIdx;
                    return (
                      <button
                        key={`document-${doc.id}`}
                        onClick={() => handleSelect(itemIdx)}
                        onMouseEnter={() => setSelectedIndex(itemIdx)}
                        className={`w-full flex items-center justify-between px-3 py-2 text-left text-xs transition-colors rounded ${
                          isSelected
                            ? 'bg-[var(--color-ink)] text-[var(--color-bg)]'
                            : 'hover:bg-[var(--color-bg-sub)] text-[var(--color-ink)]'
                        }`}
                      >
                        <div className="flex items-center gap-3 min-w-0">
                          {getEntityIcon('document')}
                          <div className="min-w-0 truncate">
                            <div className="font-medium truncate">{doc.title}</div>
                            <div
                              className={`text-[11px] truncate ${
                                isSelected ? 'text-[var(--color-bg)] opacity-80' : 'text-[var(--color-grey)]'
                              }`}
                            >
                              {doc.subtitle}
                            </div>
                          </div>
                        </div>
                        {isSelected && (
                          <CornerDownLeft className="w-3.5 h-3.5 flex-shrink-0 opacity-70 ml-2" />
                        )}
                      </button>
                    );
                  })}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Footer shortcuts */}
        <div className="px-4 py-2 border-t border-[var(--color-grey)] bg-[var(--color-bg-sub)] flex items-center justify-between text-[11px] text-[var(--color-grey)]">
          <div className="flex items-center gap-3">
            <span>
              <strong className="font-mono text-[var(--color-ink)]">↑↓</strong> Navigate
            </span>
            <span>
              <strong className="font-mono text-[var(--color-ink)]">↵</strong> Select
            </span>
            <span>
              <strong className="font-mono text-[var(--color-ink)]">ESC</strong> Close
            </span>
          </div>
          <div className="text-[10px]">
            Tenant-isolated search
          </div>
        </div>
      </div>
    </div>
  );
}
