import type { Metadata, Viewport } from "next";
import Script from "next/script";
import { archivo } from "@/lib/polices";
import { EnTete } from "@/composants/EnTete";
import { PiedDePage } from "@/composants/PiedDePage";
import { LienEvitement } from "@/composants/LienEvitement";
import { JsonLd } from "@/composants/JsonLd";
import { entrepriseJsonLd } from "@/lib/jsonld";
import { baseUrl } from "@/lib/seo";
import { entreprise } from "@/contenu/entreprise";
import "./globals.css";

export const metadata: Metadata = {
  metadataBase: baseUrl,
  title: {
    default: "Access Pub Com — Enseignes, signalétique et covering à Servon-sur-Vilaine",
    template: "%s | Access Pub Com",
  },
  description:
    "Enseignes, signalétique, covering et marquage publicitaire, textiles, petite imprimerie, objets publicitaires et décoration d'intérieur. Atelier à Servon-sur-Vilaine, près de Rennes.",
  applicationName: entreprise.nom,
  authors: [{ name: entreprise.nom, url: entreprise.url }],
  formatDetection: { telephone: true, address: true, email: true },
};

export const viewport: Viewport = {
  themeColor: "#0c0c0d",
  colorScheme: "dark",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="fr" className={archivo.variable} suppressHydrationWarning>
      <body className="flex min-h-screen flex-col bg-noir text-blanc">
        {/* Les états masqués des révélations ne s'appliquent qu'avec cette
            classe ; si le bundle ne s'exécute pas, elle est retirée. */}
        <Script id="js" strategy="beforeInteractive">
          {`document.documentElement.classList.add("js");setTimeout(function(){if(!document.documentElement.dataset.pret){document.documentElement.classList.remove("js")}},6000)`}
        </Script>
        <JsonLd data={entrepriseJsonLd()} />
        <LienEvitement />
        <EnTete />
        <main id="contenu" className="flex-1">
          {children}
        </main>
        <PiedDePage />
      </body>
    </html>
  );
}
