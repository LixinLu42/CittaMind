import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "CittaMind",
  description: "Commercial AI Agent workspace for multimodal automation and intelligent operations."
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}
