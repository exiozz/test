import type { NextConfig } from "next";

/**
 * Redirections permanentes depuis les adresses de l'ancien site WordPress.
 * Les slugs conservés (enseignes, signaletique, covering, textiles) ne
 * changent que par la barre oblique finale : le second bloc s'en charge.
 */
const redirectionsWordPress = [
  { source: "/contactez-nous", destination: "/contact" },
  { source: "/nos-autres-offres", destination: "/imprimerie-objets-publicitaires" },
  { source: "/decoration-dinterieur", destination: "/decoration-interieur" },
  { source: "/2025/01/16/giga-fit-guerande", destination: "/realisations" },
  { source: "/2025/01", destination: "/realisations" },
  { source: "/category/:slug*", destination: "/realisations" },
  { source: "/feed", destination: "/" },
];

const enTetesSecurite = [
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "X-Frame-Options", value: "SAMEORIGIN" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  { key: "Strict-Transport-Security", value: "max-age=31536000; includeSubDomains" },
  {
    key: "Permissions-Policy",
    value: "camera=(), microphone=(), geolocation=()",
  },
];

const nextConfig: NextConfig = {
  poweredByHeader: false,

  images: {
    formats: ["image/avif", "image/webp"],
    // Tant que les médias n'ont pas été rapatriés (npm run medias), les
    // photos sont servies depuis l'ancien site et optimisées à la volée.
    remotePatterns: [
      { protocol: "https", hostname: "accesspubcom.fr", pathname: "/wp-content/uploads/**" },
    ],
    deviceSizes: [640, 768, 1024, 1280, 1536, 1920, 2560],
  },

  // Les barres obliques finales de l'ancien site sont traitées ci-dessous en
  // 301 ; sans ce réglage, Next les renverrait en 308.
  skipTrailingSlashRedirect: true,

  async redirects() {
    return [
      ...redirectionsWordPress.flatMap((r) => [
        { source: `${r.source}/`, destination: r.destination, statusCode: 301 as const },
        { source: r.source, destination: r.destination, statusCode: 301 as const },
      ]),
      { source: "/:chemin+/", destination: "/:chemin+", statusCode: 301 as const },
    ];
  },

  async headers() {
    return [{ source: "/:path*", headers: enTetesSecurite }];
  },
};

export default nextConfig;
