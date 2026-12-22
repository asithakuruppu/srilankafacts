import type { Metadata } from "next";
import { Archivo, IBM_Plex_Mono } from "next/font/google";

import SiteFooter from "@/components/site-footer";
import SiteHeader from "@/components/site-header";
import { getLatest } from "@/lib/release";
import "./globals.css";

const archivo = Archivo({
  subsets: ["latin"],
  axes: ["wdth"],
  variable: "--font-archivo",
  display: "swap",
});

const plexMono = IBM_Plex_Mono({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--font-plex-mono",
  display: "swap",
});

const siteUrl = process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:3000";

export const metadata: Metadata = {
  metadataBase: new URL(siteUrl),
  title: {
    default: "Sri Lanka Facts",
    template: "%s · Sri Lanka Facts",
  },
  description:
    "Every place in Sri Lanka, every number about it, with its source. A private preview of the Census Atlas 2024.",
  openGraph: {
    title: "Sri Lanka Facts",
    description:
      "Every place in Sri Lanka, every number about it, with its source. A private preview of the Census Atlas 2024.",
    type: "website",
    locale: "en_LK",
  },
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  const latest = getLatest();
  return (
    <html lang="en" className={`${archivo.variable} ${plexMono.variable}`} suppressHydrationWarning>
      <head>
        {/* Apply a saved theme and map palette before first paint, so the page does not flash. */}
        <script
          dangerouslySetInnerHTML={{
            __html:
              'try{var t=localStorage.getItem("slf-theme");if(t==="dark"||t==="light")document.documentElement.dataset.theme=t;if(localStorage.getItem("slf-map-palette")==="classic")document.documentElement.dataset.mapPalette="classic"}catch(e){}',
          }}
        />
      </head>
      <body data-release={latest.release}>
        <SiteHeader />
        <main id="main" tabIndex={-1}>{children}</main>
        <SiteFooter />
      </body>
    </html>
  );
}
