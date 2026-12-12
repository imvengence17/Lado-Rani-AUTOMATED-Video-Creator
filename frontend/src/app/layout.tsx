import type { Metadata } from "next";
import { Geist_Mono, Plus_Jakarta_Sans } from "next/font/google";
import "./globals.css";

const plusJakarta = Plus_Jakarta_Sans({
  subsets: ["latin"],
  variable: "--font-sans",
  display: "swap",
});

const geistMono = Geist_Mono({
  subsets: ["latin"],
  variable: "--font-mono",
  display: "swap",
});

export const metadata: Metadata = {
  title: "LADO RANI — Autonomous AI Video Recreation Studio",
  description: "AI-powered video recreation, analysis, editing planning, and rendering studio.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`dark ${plusJakarta.variable} ${geistMono.variable}`} suppressHydrationWarning>
      <body className="min-h-screen bg-canvas font-sans text-white antialiased studio-grid-bg" suppressHydrationWarning>
        {children}
      </body>
    </html>
  );
}
