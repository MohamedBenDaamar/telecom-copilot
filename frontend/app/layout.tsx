import '@fontsource-variable/inter/index.css';
import './style.css';
import type { ReactNode } from 'react';

export const metadata = {
  title: 'SMS diagnostics · TelecomCopilot',
  description: 'Troubleshoot SMS delivery failures with Twilio documentation.',
};

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
