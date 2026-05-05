import type { Metadata } from 'next';
import Link from 'next/link';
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
        <nav className="app-nav" aria-label="Main navigation">
          <Link href="/dashboard">Creator Lead Discovery</Link>
          <Link href="/influencer-attribution">Influencer Attribution</Link>
        </nav>
        {children}
      </body>
    </html>
  );
}
