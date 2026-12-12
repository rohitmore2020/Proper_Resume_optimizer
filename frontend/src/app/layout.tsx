import type { Metadata } from "next";
import "./globals.css";
import { AuthProvider } from "@/context/AuthContext";
import { ToastProvider } from "@/components/ui/toast";

export const metadata: Metadata = {
  title: "ResumeAI — AI Resume Optimizer & Candidate Ranking Platform",
  description:
    "Explainable ATS resume scoring, semantic job matching, AI bullet optimization, and assistive candidate ranking.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="antialiased">
        <ToastProvider>
          <AuthProvider>{children}</AuthProvider>
        </ToastProvider>
      </body>
    </html>
  );
}
