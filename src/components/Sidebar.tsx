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
} from 'lucide-react';
import { BrandLogo } from './BrandLogo';
import { DownloadsModal } from './DownloadsModal';
import { LogoutModal } from './LogoutModal';
import { IS_DEMO_MODE } from '../lib/env';

export type NavTab =
  | 'onboarding'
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
}: Props) {
  const [showNotifications, setShowNotifications] = useState(false);
  const [isDownloadsOpen, setIsDownloadsOpen] = useState(false);
  const [isLogoutModalOpen, setIsLogoutModalOpen] = useState(false);

  const displayEmail = userEmail || 'unauthenticated';
  const displayName = displayEmail.includes('@') ? displayEmail.split('@')[0] : displayEmail;

  const findLoadsNav = [
    { id: 'onboarding' as NavTab, label: 'Onboarding', icon: Compass },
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
        className={`h-full bg-white dark:bg-[#0B0F17] border-r border-slate-200 dark:border-slate-800 flex flex-col justify-between transition-all duration-200 z-30 select-none relative ${
          collapsed ? 'w-20' : 'w-64'
        }`}
      >
        <div>
          <div className="flex items-center justify-between px-4 py-3.5 border-b border-transparent">
            <BrandLogo collapsed={collapsed} />

            <div className="flex items-center gap-1">
              <button
                onClick={onToggleDarkMode}
                className="p-1.5 text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
                title="Toggle dark mode"
              >
                {darkMode ? <Sun size={16} /> : <Moon size={16} />}
              </button>
              <button
                onClick={onToggleCollapse}
                className="p-1.5 text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
                title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
              >
                {collapsed ? <PanelLeftOpen size={16} /> : <PanelLeftClose size={16} />}
              </button>
            </div>
          </div>

          <div className="px-3 pt-3">
            {!collapsed && (
              <div className="px-3 pb-1 text-[11px] font-semibold text-slate-400 tracking-wider uppercase">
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
                        ? 'bg-[#EBF3FF] dark:bg-blue-950/40 text-[#1D68FE] dark:text-blue-400 font-bold'
                        : 'text-slate-600 dark:text-slate-400 hover:bg-slate-50 dark:hover:bg-slate-800/60 hover:text-slate-900 dark:hover:text-white'
                    }`}
                  >
                    <Icon
                      size={17}
                      className={`shrink-0 ${
                        active ? 'text-[#1D68FE] dark:text-blue-400' : 'text-slate-400'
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
              <div className="px-3 pb-1 text-[11px] font-semibold text-slate-400 tracking-wider uppercase">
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
                        ? 'bg-[#EBF3FF] dark:bg-blue-950/40 text-[#1D68FE] dark:text-blue-400 font-bold'
                        : 'text-slate-600 dark:text-slate-400 hover:bg-slate-50 dark:hover:bg-slate-800/60 hover:text-slate-900 dark:hover:text-white'
                    }`}
                  >
                    <Icon
                      size={17}
                      className={`shrink-0 ${
                        active ? 'text-[#1D68FE] dark:text-blue-400' : 'text-slate-400'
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
            <div className="rounded-2xl border border-slate-200/80 dark:border-slate-800 p-3 space-y-2 bg-slate-50/50 dark:bg-slate-900/50">
              <div className="flex items-center justify-between text-xs">
                <span className="font-medium text-slate-600 dark:text-slate-400">Workspace</span>
                <span className="font-semibold text-slate-500 text-[11px]">
                  {IS_DEMO_MODE ? 'DEMO' : 'Not connected'}
                </span>
              </div>
              <button
                onClick={() => onSelectTab('billing')}
                className="w-full py-2 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-200 text-xs font-semibold hover:bg-slate-50 transition-colors"
              >
                Billing status
              </button>
            </div>
          )}

          {showNotifications && (
            <div className="absolute bottom-16 left-3 w-64 bg-white dark:bg-[#111827] border border-slate-200 dark:border-slate-800 rounded-2xl shadow-2xl z-50 p-4 space-y-3 animate-panel-in">
              <div className="flex items-center justify-between pb-2 border-b border-slate-100 dark:border-slate-800">
                <div className="flex items-center gap-1.5 text-xs font-bold text-slate-800 dark:text-slate-200">
                  <Bell size={13} className="text-[#1D68FE]" />
                  <span>Notifications</span>
                </div>
                <Volume2 size={13} className="text-slate-400" />
              </div>
              <div className="py-5 flex flex-col items-center justify-center text-center space-y-1.5 text-slate-400">
                <Bell size={22} className="stroke-[1.5] text-slate-300 dark:text-slate-600" />
                <span className="text-xs font-medium text-slate-600 dark:text-slate-300">
                  No notifications
                </span>
                <span className="text-[10px] text-slate-400">
                  Notification feed connects in Step 04–08
                </span>
              </div>
            </div>
          )}

          <div
            className={`flex items-center text-slate-400 py-1 ${
              collapsed ? 'justify-center flex-col gap-2' : 'justify-around'
            }`}
          >
            <button
              onClick={() => setShowNotifications(!showNotifications)}
              className={`relative p-1.5 rounded-lg transition-colors ${
                showNotifications
                  ? 'bg-blue-50 dark:bg-blue-950/40 text-blue-600'
                  : 'hover:text-slate-700 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800'
              }`}
              title="Notifications"
            >
              <Bell size={16} />
            </button>

            <button
              onClick={() => onSelectTab('ai-hub')}
              className="p-1.5 hover:text-slate-700 dark:hover:text-slate-200 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
              title="AI Hub"
            >
              <Headphones size={16} />
            </button>

            <button
              onClick={() => setIsDownloadsOpen(true)}
              className="p-1.5 hover:text-slate-700 dark:hover:text-slate-200 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
              title="Downloads"
            >
              <ShoppingBag size={16} />
            </button>
          </div>

          <div className="pt-2 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between">
            <div className="flex items-center gap-2.5 overflow-hidden">
              <div className="w-8 h-8 rounded-full bg-blue-100 dark:bg-blue-950/60 text-[#1D68FE] font-bold flex items-center justify-center text-xs shrink-0">
                {displayEmail.charAt(0).toUpperCase()}
              </div>
              {!collapsed && (
                <div className="truncate text-left leading-tight">
                  <div className="text-xs font-semibold text-slate-800 dark:text-slate-200 truncate">
                    {displayName}
                  </div>
                  <div className="text-[11px] text-slate-400 truncate">
                    {displayEmail}
                  </div>
                </div>
              )}
            </div>

            {!collapsed && (
              <button
                onClick={() => setIsLogoutModalOpen(true)}
                className="p-1.5 text-slate-400 hover:text-rose-600 rounded-lg hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors"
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
    </>
  );
}
