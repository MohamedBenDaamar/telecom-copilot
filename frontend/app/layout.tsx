import '@fontsource-variable/inter/index.css';
import './style.css';
import type { ReactNode } from 'react';

export const metadata = {
  title: 'Diagnostic SMS · TelecomCopilot',
  description: 'Consulter les causes possibles d’un échec de livraison de SMS.',
};

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <html lang="fr">
      <body>{children}</body>
    </html>
  );
}
