import { useState } from 'react';
import {
  Compass,
  Search,
  Radio,
  Sparkles,
  BarChart3,
  CreditCard,
  Settings,
  Bell,
  Headphones,
  ShoppingBag,
  Moon,
  Sun,
  PanelLeftClose,
  PanelLeftOpen,
  LogOut,
  Volume2,
  CheckCheck,
  Sliders,
  AlertTriangle,
  Info,
  AlertCircle,
} from 'lucide-react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  getUnreadNotificationCount,
  listNotifications,
  markAllNotificationsAsRead,
  markNotificationAsRead,
} from '../api/notifications';
import { BrandLogo } from './BrandLogo';
import { DownloadsModal } from './DownloadsModal';
import { LogoutModal } from './LogoutModal';
import { NotificationPreferencesModal } from './NotificationPreferencesModal';
import { IS_DEMO_MODE } from '../lib/env';

export type NavTab =
  | 'onboarding'
  | 'inbox'
  | 'load-hub'
  | 'load-radar'
  | 'ai-hub'
  | 'market-intel'
  | 'billing'
  | 'settings';

interface Props {
  activeTab: NavTab;
  onSelectTab: (tab: NavTab) => void;
  collapsed: boolean;
  onToggleCollapse: () => void;
  darkMode: boolean;
  onToggleDarkMode: () => void;
  userEmail: string;
  onLogout: () => void;
  onOpenSearch?: () => void;
}

export function Sidebar({
  activeTab,
  onSelectTab,
  collapsed,
  onToggleCollapse,
  darkMode,
  onToggleDarkMode,
  userEmail,
  onLogout,
  onOpenSearch,
}: Props) {
  const queryClient = useQueryClient();
  const [showNotifications, setShowNotifications] = useState(false);
  const [isDownloadsOpen, setIsDownloadsOpen] = useState(false);
  const [isLogoutModalOpen, setIsLogoutModalOpen] = useState(false);
  const [isPreferencesOpen, setIsPreferencesOpen] = useState(false);

  const { data: unreadCount = 0 } = useQuery({
    queryKey: ['notifications', 'unread-count'],
    queryFn: getUnreadNotificationCount,
    refetchInterval: 15000,
  });

  const { data: notifData, isLoading: isLoadingNotifs } = useQuery({
    queryKey: ['notifications', 'list'],
    queryFn: () => listNotifications({ limit: 10 }),
    enabled: showNotifications,
  });

  const markAllMutation = useMutation({
    mutationFn: markAllNotificationsAsRead,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notifications'] });
    },
  });

  const markSingleMutation = useMutation({
    mutationFn: markNotificationAsRead,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notifications'] });
    },
  });

  const displayEmail = userEmail || 'unauthenticated';
  const displayName = displayEmail.includes('@') ? displayEmail.split('@')[0] : displayEmail;

  const findLoadsNav = [
    { id: 'onboarding' as NavTab, label: 'Onboarding', icon: Compass },
    { id: 'inbox' as NavTab, label: 'Inbox (Qabul)', icon: Headphones },
    { id: 'load-hub' as NavTab, label: 'Load Hub', icon: Search },
    { id: 'load-radar' as NavTab, label: 'Load Radar', icon: Radio },
    { id: 'ai-hub' as NavTab, label: 'AI Hub', icon: Sparkles },
    { id: 'market-intel' as NavTab, label: 'Market Intel', icon: BarChart3 },
  ];

  const organizationNav = [
    { id: 'billing' as NavTab, label: 'Billing', icon: CreditCard },
    { id: 'settings' as NavTab, label: 'Settings', icon: Settings },
  ];

  return (
    <>
      <aside
        className={`h-full bg-[var(--color-bg)] border-r border-[var(--color-border)] flex flex-col justify-between transition-all duration-200 z-30 select-none relative ${
          collapsed ? 'w-20' : 'w-64'
        }`}
      >
        <div>
          <div className="flex items-center justify-between px-4 py-3.5 border-b border-transparent">
            <BrandLogo collapsed={collapsed} />

            <div className="flex items-center gap-1">
              <button
                onClick={onToggleDarkMode}
                className="p-1.5 text-[var(--color-grey)] hover:text-[var(--color-ink)] rounded-lg hover:bg-[var(--color-hover)] transition-colors"
              >
                {darkMode ? <Sun size={16} /> : <Moon size={16} />}
              </button>
              <button
                onClick={onToggleCollapse}
                className="p-1.5 text-[var(--color-grey)] hover:text-[var(--color-ink)] rounded-lg hover:bg-[var(--color-hover)] transition-colors"
                title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
              >
                {collapsed ? <PanelLeftOpen size={16} /> : <PanelLeftClose size={16} />}
              </button>
            </div>
          </div>

          <div className="px-3 pt-3">
            {onOpenSearch && (
              <button
                onClick={onOpenSearch}
                title="Global Search (⌘K / Ctrl+K)"
                className="w-full flex items-center gap-2 px-3 py-2 mb-3 rounded border border-[var(--color-border)] text-xs text-[var(--color-grey)] hover:text-[var(--color-ink)] hover:border-[var(--color-ink)] transition-colors"
              >
                <Search size={14} className="flex-shrink-0" />
                {!collapsed && (
                  <div className="flex-1 flex items-center justify-between">
                    <span>Search...</span>
                    <kbd className="font-mono text-[10px] border border-[var(--color-border)] px-1 rounded">⌘K</kbd>
                  </div>
                )}
              </button>
            )}

            {!collapsed && (
              <div className="px-3 pb-1 text-[11px] font-semibold text-[var(--color-grey)] tracking-wider uppercase">
                Operations
              </div>
            )}
            <nav className="space-y-1">
              {findLoadsNav.map((item) => {
                const active = activeTab === item.id;
                const Icon = item.icon;
                return (
                  <button
                    key={item.id}
                    onClick={() => onSelectTab(item.id)}
                    title={collapsed ? item.label : undefined}
                    className={`w-full flex items-center gap-3 px-3 py-2 rounded-xl text-xs font-semibold transition-all ${
                      active
                        ? 'bg-[var(--color-active)] text-[var(--color-ink)] font-bold'
                        : 'text-[var(--color-grey)] hover:bg-[var(--color-hover)] hover:text-[var(--color-ink)]'
                    }`}
                  >
                    <Icon
                      size={17}
                      className={`shrink-0 ${
                        active ? 'text-[var(--color-ink)]' : 'text-[var(--color-grey)]'
                      }`}
                    />
                    {!collapsed && <span className="flex-1 text-left">{item.label}</span>}
                  </button>
                );
              })}
            </nav>
          </div>

          <div className="px-3 pt-5">
            {!collapsed && (
              <div className="px-3 pb-1 text-[11px] font-semibold text-[var(--color-grey)] tracking-wider uppercase">
                Organization
              </div>
            )}
            <nav className="space-y-1">
              {organizationNav.map((item) => {
                const active = activeTab === item.id;
                const Icon = item.icon;
                return (
                  <button
                    key={item.id}
                    onClick={() => onSelectTab(item.id)}
                    title={collapsed ? item.label : undefined}
                    className={`w-full flex items-center gap-3 px-3 py-2 rounded-xl text-xs font-semibold transition-all ${
                      active
                        ? 'bg-[var(--color-active)] text-[var(--color-ink)] font-bold'
                        : 'text-[var(--color-grey)] hover:bg-[var(--color-hover)] hover:text-[var(--color-ink)]'
                    }`}
                  >
                    <Icon
                      size={17}
                      className={`shrink-0 ${
                        active ? 'text-[var(--color-ink)]' : 'text-[var(--color-grey)]'
                      }`}
                    />
                    {!collapsed && <span className="text-left">{item.label}</span>}
                  </button>
                );
              })}
            </nav>
          </div>
        </div>

        <div className="p-3 space-y-3 relative">
          {!collapsed && (
            <div className="rounded-2xl border border-[var(--color-border)] p-3 space-y-2 bg-[var(--color-bg-sub)]">
              <div className="flex items-center justify-between text-xs">
                <span className="font-medium text-[var(--color-grey)]">Workspace</span>
                <span className="font-semibold text-[var(--color-grey)] text-[11px]">
                  {IS_DEMO_MODE ? 'DEMO' : 'Not connected'}
                </span>
              </div>
              <button
                onClick={() => onSelectTab('billing')}
                className="w-full py-2 px-3 rounded-xl border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-ink)] text-xs font-semibold hover:bg-[var(--color-hover)] transition-colors"
              >
                Billing status
              </button>
            </div>
          )}

          {showNotifications && (
            <div className="absolute bottom-16 left-3 w-80 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-xl z-50 p-3 space-y-3 animate-panel-in max-h-96 flex flex-col">
              <div className="flex items-center justify-between pb-2 border-b border-[var(--color-border)]">
                <div className="flex items-center gap-1.5 text-xs font-bold text-[var(--color-ink)]">
                  <Bell size={14} className="text-[var(--color-ink)]" />
                  <span>Notifications {unreadCount > 0 && `(${unreadCount})`}</span>
                </div>
                <div className="flex items-center gap-1">
                  {unreadCount > 0 && (
                    <button
                      onClick={() => markAllMutation.mutate()}
                      disabled={markAllMutation.isPending}
                      className="p-1 text-[var(--color-grey)] hover:text-[var(--color-ink)] rounded transition-colors text-[10px] font-semibold flex items-center gap-1"
                      title="Mark all as read"
                    >
                      <CheckCheck size={12} /> Read all
                    </button>
                  )}
                  <button
                    onClick={() => {
                      setShowNotifications(false);
                      setIsPreferencesOpen(true);
                    }}
                    className="p-1 text-[var(--color-grey)] hover:text-[var(--color-ink)] rounded transition-colors"
                    title="Notification preferences"
                  >
                    <Sliders size={13} />
                  </button>
                </div>
              </div>

              <div className="overflow-y-auto space-y-2 flex-1 text-xs pr-1">
                {isLoadingNotifs ? (
                  <div className="py-6 text-center text-[var(--color-grey)]">Loading alerts…</div>
                ) : !notifData?.items || notifData.items.length === 0 ? (
                  <div className="py-8 flex flex-col items-center justify-center text-center space-y-1.5 text-[var(--color-grey)]">
                    <Bell size={22} className="stroke-[1.5]" />
                    <span className="text-xs font-medium text-[var(--color-ink)]">
                      All caught up!
                    </span>
                    <span className="text-[10px] text-[var(--color-grey)]">
                      No unread or recent notifications
                    </span>
                  </div>
                ) : (
                  notifData.items.map((n) => {
                    const SeverityIcon =
                      n.severity === 'critical' || n.severity === 'error'
                        ? AlertCircle
                        : n.severity === 'warning'
                        ? AlertTriangle
                        : Info;

                    return (
                      <div
                        key={n.id}
                        className={`p-2.5 rounded-lg border transition-colors flex flex-col gap-1 ${
                          n.is_read
                            ? 'bg-[var(--color-bg)] border-[var(--color-border)] opacity-70'
                            : 'bg-[var(--color-bg-sub)] border-[var(--color-border)] font-medium'
                        }`}
                      >
                        <div className="flex items-start justify-between gap-1.5">
                          <div className="flex items-center gap-1.5 text-xs text-[var(--color-ink)] font-semibold truncate">
                            <SeverityIcon size={13} className="shrink-0" />
                            <span className="truncate">{n.title}</span>
                          </div>
                          {!n.is_read && (
                            <button
                              onClick={() => markSingleMutation.mutate(n.id)}
                              className="text-[10px] text-[var(--color-grey)] hover:text-[var(--color-ink)] underline shrink-0"
                            >
                              read
                            </button>
                          )}
                        </div>
                        <p className="text-[11px] text-[var(--color-grey)] leading-snug line-clamp-2">
                          {n.body}
                        </p>
                        <span className="text-[9px] text-[var(--color-grey)] font-mono">
                          {new Date(n.created_at).toLocaleTimeString([], {
                            hour: '2-digit',
                            minute: '2-digit',
                          })}
                        </span>
                      </div>
                    );
                  })
                )}
              </div>
            </div>
          )}

          <div
            className={`flex items-center text-[var(--color-grey)] py-1 ${
              collapsed ? 'justify-center flex-col gap-2' : 'justify-around'
            }`}
          >
            <button
              onClick={() => setShowNotifications(!showNotifications)}
              className={`relative p-1.5 rounded-lg transition-colors ${
                showNotifications
                  ? 'bg-[var(--color-active)] text-[var(--color-ink)]'
                  : 'hover:text-[var(--color-ink)] hover:bg-[var(--color-hover)]'
              }`}
              title="Notifications"
            >
              <Bell size={16} />
              {unreadCount > 0 && (
                <span className="absolute -top-1 -right-1 min-w-[14px] h-[14px] px-1 rounded-full bg-[var(--color-ink)] text-[var(--color-bg)] text-[9px] font-bold flex items-center justify-center leading-none">
                  {unreadCount > 9 ? '9+' : unreadCount}
                </span>
              )}
            </button>

            <button
              onClick={() => onSelectTab('ai-hub')}
              className="p-1.5 hover:text-[var(--color-ink)] rounded-lg hover:bg-[var(--color-hover)] transition-colors"
              title="AI Hub"
            >
              <Headphones size={16} />
            </button>

            <button
              onClick={() => setIsDownloadsOpen(true)}
              className="p-1.5 hover:text-[var(--color-ink)] rounded-lg hover:bg-[var(--color-hover)] transition-colors"
              title="Downloads"
            >
              <ShoppingBag size={16} />
            </button>
          </div>

          <div className="pt-2 border-t border-[var(--color-border)] flex items-center justify-between">
            <div className="flex items-center gap-2.5 overflow-hidden">
              <div className="w-8 h-8 rounded-full bg-[var(--color-active)] text-[var(--color-ink)] font-bold flex items-center justify-center text-xs shrink-0">
                {displayEmail.charAt(0).toUpperCase()}
              </div>
              {!collapsed && (
                <div className="truncate text-left leading-tight">
                  <div className="text-xs font-semibold text-[var(--color-ink)] truncate">
                    {displayName}
                  </div>
                  <div className="text-[11px] text-[var(--color-grey)] truncate">
                    {displayEmail}
                  </div>
                </div>
              )}
            </div>

            {!collapsed && (
              <button
                onClick={() => setIsLogoutModalOpen(true)}
                className="p-1.5 text-[var(--color-grey)] hover:text-[var(--color-ink)] rounded-lg hover:bg-[var(--color-hover)] transition-colors"
                title="Logout"
              >
                <LogOut size={15} />
              </button>
            )}
          </div>
        </div>
      </aside>

      <DownloadsModal
        isOpen={isDownloadsOpen}
        onClose={() => setIsDownloadsOpen(false)}
      />

      <LogoutModal
        isOpen={isLogoutModalOpen}
        onClose={() => setIsLogoutModalOpen(false)}
        onConfirm={() => {
          setIsLogoutModalOpen(false);
          onLogout();
        }}
      />

      <NotificationPreferencesModal
        isOpen={isPreferencesOpen}
        onClose={() => setIsPreferencesOpen(false)}
      />
    </>
  );
}
