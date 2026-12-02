import type { Metadata } from "next";
import { Inter } from "next/font/google";

import "./globals.css";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });

export const metadata: Metadata = {
  title: "DocuGo — Ask your PDFs, with page citations",
  description:
    "Upload a PDF and ask questions in English or Taglish. Every answer cites the page it came from, and DocuGo says so when the answer isn't in your documents.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" data-theme="dark" className={inter.variable}>
      <body className="antialiased">{children}</body>
    </html>
  );
}
