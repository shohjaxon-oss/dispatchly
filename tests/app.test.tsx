import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import App from '../src/App';
import { DemoBanner } from '../src/components/DemoBanner';

describe('Dispatchly App Shell (non-demo mode)', () => {
  it('renders honest unconnected sign-in screen without demo banner', () => {
    render(<App />);
    expect(screen.getByText(/Dispatchly — US Freight Dispatch Workstation/i)).toBeInTheDocument();
    expect(screen.getByTestId('auth-not-connected')).toBeInTheDocument();
    expect(screen.getByText(/Sign-in not connected yet/i)).toBeInTheDocument();
    expect(screen.queryByTestId('demo-banner')).not.toBeInTheDocument();
  });

  it('does not render DemoBanner when VITE_DEMO_MODE is not true', () => {
    const { container } = render(<DemoBanner />);
    expect(container.firstChild).toBeNull();
  });
});
