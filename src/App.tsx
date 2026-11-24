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
import { FloatingChatWidget } from './components/FloatingChatWidget';
import { StripeCheckoutModal } from './components/StripeCheckoutModal';
import { ConnectEmailModal } from './components/ConnectEmailModal';
import { Toaster, toast } from 'sonner';

export default function App() {
  const [isLoggedIn, setIsLoggedIn] = useState<boolean>(() => {
    return localStorage.getItem('numeo_auth') === 'true';
  });
  const [userEmail, setUserEmail] = useState<string>(() => {
    return localStorage.getItem('numeo_user_email') || 'iamshokhjaxon@gmail.com';
  });
  const [activeTab, setActiveTab] = useState<NavTab>('onboarding');
  const [sidebarCollapsed, setSidebarCollapsed] = useState<boolean>(false);
  const [darkMode, setDarkMode] = useState<boolean>(false);

  // Subscription and Modals State
  const [subscriptionPlan, setSubscriptionPlan] = useState<'Free' | 'Pro' | 'Ultra'>('Pro');
  const [isStripeOpen, setIsStripeOpen] = useState(false);
  const [isConnectEmailOpen, setIsConnectEmailOpen] = useState(false);
  const [connectedEmail, setConnectedEmail] = useState<string | null>(null);

  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [darkMode]);

  const handleLogin = (email: string) => {
    const finalEmail = email || 'iamshokhjaxon@gmail.com';
    setIsLoggedIn(true);
    setUserEmail(finalEmail);
    localStorage.setItem('numeo_auth', 'true');
    localStorage.setItem('numeo_user_email', finalEmail);
  };

  const handleLogout = () => {
    setIsLoggedIn(false);
    localStorage.removeItem('numeo_auth');
  };

  const handleSubscribeSuccess = (plan: string) => {
    setSubscriptionPlan(plan === 'Ultra' ? 'Ultra' : 'Pro');
    setIsStripeOpen(false);
    toast.success(`Subscribed to Numeo Spot ${plan}!`, {
      description: 'Unlimited loads & AI broker negotiation unlocked.',
    });
  };

  const handleEmailConnected = (email: string) => {
    setConnectedEmail(email);
    setIsConnectEmailOpen(false);
    toast.success(`Connected email: ${email}`, {
      description: 'Numeo Spot AI is now ready to auto-dispatch outreach.',
    });
  };

  // If not logged in, show Numeo Spot Login Page (Image 1)
  if (!isLoggedIn) {
    return (
      <LoginPage
        onLogin={handleLogin}
        darkMode={darkMode}
        onToggleDarkMode={() => setDarkMode(!darkMode)}
      />
    );
  }

  // If logged in, show full Numeo Dashboard with Sidebar & Active View (Images 2-7)
  return (
    <div className="flex h-screen w-screen overflow-hidden bg-white text-slate-900 font-sans">
      {/* Numeo Left Sidebar (Images 2-7) */}
      <Sidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        collapsed={sidebarCollapsed}
        onToggleCollapse={() => setSidebarCollapsed(!sidebarCollapsed)}
        darkMode={darkMode}
        onToggleDarkMode={() => setDarkMode(!darkMode)}
        userEmail={userEmail}
        onLogout={handleLogout}
        onOpenStripe={() => setIsStripeOpen(true)}
        plan={subscriptionPlan}
      />

      {/* Main Content Area */}
      <main className="flex-1 h-screen overflow-y-auto flex flex-col bg-white">
        {activeTab === 'onboarding' && (
          <OnboardingView
            onGoToLoadHub={() => setActiveTab('load-hub')}
            onGoToSettings={() => setActiveTab('settings')}
            onOpenConnectEmail={() => setIsConnectEmailOpen(true)}
          />
        )}

        {activeTab === 'load-hub' && <LoadHubView />}

        {activeTab === 'load-radar' && <LoadRadarView />}

        {activeTab === 'ai-hub' && <AIHubView />}

        {activeTab === 'market-intel' && <MarketIntelView />}

        {activeTab === 'billing' && (
          <BillingView
            onOpenStripe={() => setIsStripeOpen(true)}
            currentPlan={subscriptionPlan}
          />
        )}

        {activeTab === 'settings' && (
          <SettingsView
            onOpenConnectEmail={() => setIsConnectEmailOpen(true)}
            connectedEmail={connectedEmail}
          />
        )}
      </main>

      {/* Floating Intercom AI Support Widget (Exact Image 3 replica) */}
      <FloatingChatWidget />

      {/* Real Stripe Checkout Modal (Exact Image 8 replica) */}
      <StripeCheckoutModal
        isOpen={isStripeOpen}
        onClose={() => setIsStripeOpen(false)}
        onSuccess={handleSubscribeSuccess}
      />

      {/* AICPA SOC-2 Connect Email Modal (Exact Image 2 modal replica) */}
      <ConnectEmailModal
        isOpen={isConnectEmailOpen}
        onClose={() => setIsConnectEmailOpen(false)}
        onConnected={handleEmailConnected}
      />

      {/* Sonner Modern Toast Notification Provider */}
      <Toaster position="top-right" richColors closeButton />
    </div>
  );
}
