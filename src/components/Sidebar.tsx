import {
  Compass,
  Search,
  Radio,
  Sparkles,
  BarChart3,
  CreditCard,
  Settings,
  Gift,
  Bell,
  Headphones,
  ShoppingBag,
  Moon,
  Sun,
  PanelLeftClose,
  PanelLeftOpen,
  LogOut,
} from 'lucide-react';
import { NumeoLogo } from './NumeoLogo';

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
  onOpenStripe?: () => void;
  plan?: string;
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
  onOpenStripe,
  plan = 'Pro',
}: Props) {
  const findLoadsNav = [
    { id: 'onboarding' as NavTab, label: 'Onboarding', icon: Compass },
    { id: 'load-hub' as NavTab, label: 'Load Hub', icon: Search },
    { id: 'load-radar' as NavTab, label: 'Load Radar', icon: Radio },
    { id: 'ai-hub' as NavTab, label: 'AI Hub', icon: Sparkles },
    { id: 'market-intel' as NavTab, label: 'Market Intel', icon: BarChart3, badge: 'NEW' },
  ];

  const organizationNav = [
    { id: 'billing' as NavTab, label: 'Billing', icon: CreditCard },
    { id: 'settings' as NavTab, label: 'Settings', icon: Settings },
  ];

  return (
    <aside
      className={`h-screen bg-white border-r border-slate-200 flex flex-col justify-between transition-all duration-200 z-30 select-none ${collapsed ? 'w-20' : 'w-64'
        }`}
    >
      {/* Top Header */}
      <div>
        <div className="flex items-center justify-between px-4 py-3.5 border-b border-transparent">
          <NumeoLogo collapsed={collapsed} />

          <div className="flex items-center gap-1">
            <button
              onClick={onToggleDarkMode}
              className="p-1.5 text-slate-400 hover:text-slate-700 rounded-lg hover:bg-slate-100 transition-colors"
              title="Toggle dark mode"
            >
              {darkMode ? <Sun size={16} /> : <Moon size={16} />}
            </button>
            <button
              onClick={onToggleCollapse}
              className="p-1.5 text-slate-400 hover:text-slate-700 rounded-lg hover:bg-slate-100 transition-colors"
              title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            >
              {collapsed ? <PanelLeftOpen size={16} /> : <PanelLeftClose size={16} />}
            </button>
          </div>
        </div>

        {/* Navigation Section 1: FIND LOADS */}
        <div className="px-3 pt-3">
          {!collapsed && (
            <div className="px-3 pb-1 text-[11px] font-semibold text-slate-400 tracking-wider uppercase">
              Find Loads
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
                  className={`w-full flex items-center gap-3 px-3 py-2 rounded-xl text-xs font-semibold transition-all ${active
                      ? 'bg-[#EBF3FF] text-[#1D68FE]'
                      : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'
                    }`}
                >
                  <Icon
                    size={17}
                    className={`shrink-0 ${active ? 'text-[#1D68FE]' : 'text-slate-500'}`}
                  />
                  {!collapsed && (
                    <span className="flex-1 text-left flex items-center justify-between">
                      <span>{item.label}</span>
                      {item.badge && (
                        <span className="bg-emerald-50 text-emerald-600 text-[10px] font-bold px-1.5 py-0.2 rounded">
                          {item.badge}
                        </span>
                      )}
                    </span>
                  )}
                </button>
              );
            })}
          </nav>
        </div>

        {/* Navigation Section 2: ORGANIZATION */}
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
                  className={`w-full flex items-center gap-3 px-3 py-2 rounded-xl text-xs font-semibold transition-all ${active
                      ? 'bg-[#EBF3FF] text-[#1D68FE]'
                      : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'
                    }`}
                >
                  <Icon
                    size={17}
                    className={`shrink-0 ${active ? 'text-[#1D68FE]' : 'text-slate-500'}`}
                  />
                  {!collapsed && <span className="text-left">{item.label}</span>}
                </button>
              );
            })}
          </nav>
        </div>
      </div>

      {/* Bottom Area: Promo, Usage, Icons, User Profile */}
      <div className="p-3 space-y-3">
        {!collapsed && (
          <>
            {/* Promo link */}
            <button
              onClick={() => onSelectTab('billing')}
              className="w-full flex items-center gap-2 text-xs font-semibold text-slate-700 hover:text-[#1D68FE] transition-colors px-1"
            >
              <Gift size={15} className="text-amber-500" />
              <span>Get 1 Month Free</span>
            </button>

            {/* Usage Progress Card */}
            <div className="rounded-2xl border border-slate-200/80 p-3 space-y-2 bg-slate-50/50">
              <div className="flex items-center justify-between text-xs">
                <span className="font-medium text-slate-600">Usage</span>
                <span className="font-semibold text-slate-400 font-normal text-[11px]">0%</span>
              </div>
              <div className="w-full h-1.5 bg-slate-200 rounded-full overflow-hidden">
                <div className="w-0 h-full bg-[#1D68FE] rounded-full" />
              </div>
              <button
                onClick={() => (onOpenStripe ? onOpenStripe() : onSelectTab('billing'))}
                className="w-full py-2 px-3 rounded-xl bg-[#1D68FE] hover:bg-[#1554D1] text-white text-xs font-semibold transition-colors shadow-2xs"
              >
                {plan === 'Ultra' ? 'Ultra Active' : 'Upgrade plan'}
              </button>
            </div>
          </>
        )}

        {/* Notification Icons Tray */}
        <div className={`flex items-center text-slate-400 py-1 ${collapsed ? 'justify-center flex-col gap-2' : 'justify-around'}`}>
          <button className="relative p-1.5 hover:text-slate-700 rounded-lg hover:bg-slate-100 transition-colors">
            <Bell size={16} />
            <span className="absolute top-1 right-1 w-3.5 h-3.5 bg-amber-500 text-white rounded-full text-[9px] font-bold flex items-center justify-center">
              1
            </span>
          </button>
          <button className="p-1.5 hover:text-slate-700 rounded-lg hover:bg-slate-100 transition-colors">
            <Headphones size={16} />
          </button>
          <button className="p-1.5 hover:text-slate-700 rounded-lg hover:bg-slate-100 transition-colors">
            <ShoppingBag size={16} />
          </button>
        </div>

        {/* User Account / Profile */}
        <div className="pt-2 border-t border-slate-100 flex items-center justify-between">
          <div className="flex items-center gap-2.5 overflow-hidden">
            <div className="w-8 h-8 rounded-full bg-blue-100 text-[#1D68FE] font-bold flex items-center justify-center text-xs shrink-0">
              {userEmail.charAt(0).toUpperCase()}
            </div>
            {!collapsed && (
              <div className="truncate text-left leading-tight">
                <div className="text-xs font-semibold text-slate-800 truncate">
                  {userEmail.split('@')[0]}
                </div>
                <div className="text-[11px] text-slate-400 truncate">
                  {userEmail}
                </div>
              </div>
            )}
          </div>

          {!collapsed && (
            <button
              onClick={onLogout}
              className="p-1.5 text-slate-400 hover:text-red-600 rounded-lg hover:bg-slate-50 transition-colors"
              title="Logout"
            >
              <LogOut size={15} />
            </button>
          )}
        </div>
      </div>
    </aside>
  );
}
