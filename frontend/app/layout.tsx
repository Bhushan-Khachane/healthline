import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "HealthLine - Provider Dashboard",
  description: "Manage your clinic, patients, and appointments",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-gray-50">{children}</body>
    </html>
  );
}
