import { useState, useEffect } from 'react';
import { LoginPage } from './components/LoginPage';
import { Sidebar, type NavTab } from './components/Sidebar';
import { OnboardingView } from './components/OnboardingView';
import { IngestionInboxView } from './components/IngestionInboxView';
import { LoadHubView } from './components/LoadHubView';
import { LoadRadarView } from './components/LoadRadarView';
import { AIHubView } from './components/AIHubView';
import { MarketIntelView } from './components/MarketIntelView';
import { BillingView } from './components/BillingView';
import { SettingsView } from './components/SettingsView';
import { CommandPalette } from './components/CommandPalette';
import { AssistantWidget } from './components/AssistantWidget';
import { DemoBanner } from './components/DemoBanner';
import { DemoChatWidget } from './demo/DemoChatWidget';
import { IS_DEMO_MODE } from './lib/env';
import { Toaster } from 'sonner';
import { useAuth } from './context/AuthContext';
import { translations } from './lib/i18n';

export default function App() {
  const { user, isAuthenticated, logout } = useAuth();
  const [activeTab, setActiveTab] = useState<NavTab>('onboarding');
  const [sidebarCollapsed, setSidebarCollapsed] = useState<boolean>(false);
  const [darkMode, setDarkMode] = useState<boolean>(false);
  const [isSearchOpen, setIsSearchOpen] = useState<boolean>(false);

  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [darkMode]);

  useEffect(() => {
    const handleGlobalKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setIsSearchOpen((prev) => !prev);
      }
    };
    window.addEventListener('keydown', handleGlobalKeyDown);
    return () => window.removeEventListener('keydown', handleGlobalKeyDown);
  }, []);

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

  const userEmail = user?.email || (IS_DEMO_MODE ? 'demo@dispatchly.local' : 'dispatcher@dispatchly.local');

  return (
    <div
      className={`flex flex-col h-screen w-screen overflow-hidden ${
        darkMode ? 'dark' : ''
      } bg-[var(--color-bg)] text-[var(--color-ink)] font-sans`}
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
          onOpenSearch={() => setIsSearchOpen(true)}
        />

        <main className="flex-1 min-w-0 h-full overflow-hidden flex flex-col bg-[var(--color-bg-sub)]">
          {activeTab === 'onboarding' && (
            <OnboardingView
              onGoToLoadHub={() => setActiveTab('load-hub')}
              onGoToSettings={() => setActiveTab('settings')}
            />
          )}
          {activeTab === 'inbox' && (
            <IngestionInboxView
              carriers={[]}
              selectedCarrierId={null}
              t={translations.en}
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

      <CommandPalette
        isOpen={isSearchOpen}
        onClose={() => setIsSearchOpen(false)}
        onNavigate={(tab) => {
          setActiveTab(tab);
          setIsSearchOpen(false);
        }}
      />

      {IS_DEMO_MODE && !isAuthenticated ? (
        <DemoChatWidget />
      ) : (
        <AssistantWidget onNavigate={(tab) => setActiveTab(tab)} />
      )}
      <Toaster position="top-right" richColors closeButton />
    </div>
  );
}
