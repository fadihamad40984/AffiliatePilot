import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'AffiliatePilot - Dashboard',
  description: 'YouTuber Discovery and Contact Search System',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body suppressHydrationWarning>
        {children}
      </body>
    </html>
  );
}
