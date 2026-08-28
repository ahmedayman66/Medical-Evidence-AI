import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Medical Evidence RAG | Adult Primary Hypertension Decision Support",
  description:
    "Evidence-grounded, multi-lingual clinical decision support RAG system citing NICE NG136 and WHO 2021 guidelines with multi-stage safety guardrails.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
