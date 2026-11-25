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
import { Toaster, toast } from 'sonner';

const AUTH_KEY = 'yolbars_demo_auth';
const EMAIL_KEY = 'yolbars_demo_email';

export default function App() {
  const [isLoggedIn, setIsLoggedIn] = useState<boolean>(() => {
    if (!IS_DEMO_MODE) return false;
    return localStorage.getItem(AUTH_KEY) === 'true';
  });
  const [userEmail, setUserEmail] = useState<string>(() => {
    if (!IS_DEMO_MODE) return '';
    return localStorage.getItem(EMAIL_KEY) || 'demo@yolbars.local';
  });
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

  const handleLogin = (email: string) => {
    if (!IS_DEMO_MODE) {
      toast.info('Sign-in is not connected yet', {
        description: 'Real JWT + MFA authentication arrives in Steps 02–03.',
      });
      return;
    }
    const finalEmail = email.trim() || 'demo@yolbars.local';
    setIsLoggedIn(true);
    setUserEmail(finalEmail);
    localStorage.setItem(AUTH_KEY, 'true');
    localStorage.setItem(EMAIL_KEY, finalEmail);
  };

  const handleLogout = () => {
    setIsLoggedIn(false);
    localStorage.removeItem(AUTH_KEY);
    localStorage.removeItem(EMAIL_KEY);
  };

  if (!isLoggedIn) {
    return (
      <div className="min-h-screen flex flex-col">
        <DemoBanner />
        <LoginPage
          onLogin={handleLogin}
          darkMode={darkMode}
          onToggleDarkMode={() => setDarkMode(!darkMode)}
        />
        <Toaster position="top-right" richColors closeButton />
      </div>
    );
  }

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
          onLogout={handleLogout}
        />

        <main className="flex-1 h-full overflow-y-auto flex flex-col bg-white dark:bg-[#0B0F17]">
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

      {IS_DEMO_MODE && <DemoChatWidget />}

      <Toaster position="top-right" richColors closeButton />
    </div>
  );
}
