import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "CittaMind",
  description: "Internal AI Agent Workspace for cc-mini and MiniMax multimodal capabilities."
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
