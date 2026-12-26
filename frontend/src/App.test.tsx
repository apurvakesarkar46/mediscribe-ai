import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import '@testing-library/jest-dom';
import { MemoryRouter } from 'react-router-dom';
import { LandingPage } from './pages/LandingPage';
import { StatusBadge, LanguageBadge } from './components/StatusBadge';

describe('MediScribe AI Frontend', () => {
  it('renders LandingPage headline and key CTAs', () => {
    render(
      <MemoryRouter>
        <LandingPage />
      </MemoryRouter>
    );
    expect(screen.getByText(/Turn multilingual OPD consultations/i)).toBeInTheDocument();
    expect(screen.getByText(/Clinical AI Chatbot/i)).toBeInTheDocument();
  });

  it('renders StatusBadge and LanguageBadge properly', () => {
    render(
      <div>
        <StatusBadge status="pending_review" />
        <LanguageBadge code="kn" />
      </div>
    );
    expect(screen.getByText(/pending review/i)).toBeInTheDocument();
    expect(screen.getByText('Kannada')).toBeInTheDocument();
  });
});
