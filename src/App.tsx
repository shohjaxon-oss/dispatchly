import { useState, useEffect } from 'react';
import { LoginPage } from './components/LoginPage';
import { Sidebar, type NavTab } from './components/Sidebar';
import { OnboardingView } from './components/OnboardingView';
import { LoadHubView } from './components/LoadHubView';
import { LoadRadarView } from './components/LoadRadarView';
import { AIHubView } from './components/AIHubView';
import { MarketIntelView } from './components/MarketIntelView';
import { BillingView } from './components/BillingView';
import { SettingsView } from './components/SettingsView';
import { DemoBanner } from './components/DemoBanner';
import { DemoChatWidget } from './demo/DemoChatWidget';
import { IS_DEMO_MODE } from './lib/env';
import { Toaster } from 'sonner';
import { useAuth } from './context/AuthContext';

export default function App() {
  const { user, isAuthenticated, logout } = useAuth();
  const [activeTab, setActiveTab] = useState<NavTab>('onboarding');
  const [sidebarCollapsed, setSidebarCollapsed] = useState<boolean>(false);
  const [darkMode, setDarkMode] = useState<boolean>(false);

  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [darkMode]);

  if (!isAuthenticated && !IS_DEMO_MODE) {
    return (
      <div className="min-h-screen flex flex-col">
        <DemoBanner />
        <LoginPage
          darkMode={darkMode}
          onToggleDarkMode={() => setDarkMode(!darkMode)}
        />
        <Toaster position="top-right" richColors closeButton />
      </div>
    );
  }

  const userEmail = user?.email || (IS_DEMO_MODE ? 'demo@yolbars.local' : 'dispatcher@yolbars.local');

  return (
    <div
      className={`flex flex-col h-screen w-screen overflow-hidden ${
        darkMode ? 'dark bg-[#0B0F17] text-slate-100' : 'bg-white text-slate-900'
      } font-sans`}
    >
      <DemoBanner />

      <div className="flex flex-1 min-h-0 overflow-hidden">
        <Sidebar
          activeTab={activeTab}
          onSelectTab={setActiveTab}
          collapsed={sidebarCollapsed}
          onToggleCollapse={() => setSidebarCollapsed(!sidebarCollapsed)}
          darkMode={darkMode}
          onToggleDarkMode={() => setDarkMode(!darkMode)}
          userEmail={userEmail}
          onLogout={logout}
        />

        <main className="flex-1 min-w-0 h-full overflow-hidden flex flex-col bg-slate-50 dark:bg-[#070A0F]">
          {activeTab === 'onboarding' && (
            <OnboardingView
              onGoToLoadHub={() => setActiveTab('load-hub')}
              onGoToSettings={() => setActiveTab('settings')}
            />
          )}
          {activeTab === 'load-hub' && <LoadHubView />}
          {activeTab === 'load-radar' && <LoadRadarView />}
          {activeTab === 'ai-hub' && <AIHubView />}
          {activeTab === 'market-intel' && <MarketIntelView />}
          {activeTab === 'billing' && <BillingView />}
          {activeTab === 'settings' && <SettingsView />}
        </main>
      </div>

      <DemoChatWidget />
      <Toaster position="top-right" richColors closeButton />
    </div>
  );
}
