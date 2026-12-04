import type { NextConfig } from "next";

const supabase = process.env.NEXT_PUBLIC_SUPABASE_URL ?? "https://*.supabase.co";
// the second project: videos, and the whole app while the main one is blocked (lib/supabase/target.ts, 04/12/2026)
const media = "https://zpjjrsgosphapghxlbsl.supabase.co";

// Browser-side hardening: no framing, no foreign scripts, connections only to this site and Supabase.
const CSP = [
  "default-src 'self'",
  "script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval'", // wasm: the in-browser ffmpeg that shrinks an uploaded recording
  "style-src 'self' 'unsafe-inline'",
  `img-src 'self' data: blob: ${supabase} ${media}`,
  `media-src 'self' blob: ${supabase} ${media}`, // studio podcasts / videos (the app storage + the media project, 12/11/2026)
  "font-src 'self' data:",
  `connect-src 'self' ${supabase} ${supabase.replace("https://", "wss://")} ${media} wss://zpjjrsgosphapghxlbsl.supabase.co`,
  "worker-src 'self' blob:",
  "frame-src https://drive.google.com https://www.falstad.com", // the lab's virtual workbench (CircuitJS)
  "frame-ancestors 'none'",
  "object-src 'none'",
  "base-uri 'self'",
  "form-action 'self'",
  "upgrade-insecure-requests",
].join("; ");

const securityHeaders = [
  { key: "Content-Security-Policy", value: CSP },
  { key: "Strict-Transport-Security", value: "max-age=63072000; includeSubDomains; preload" },
  { key: "X-Frame-Options", value: "DENY" },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=(), payment=(), usb=()" },
  { key: "Cross-Origin-Opener-Policy", value: "same-origin" },
];

const nextConfig: NextConfig = {
  poweredByHeader: false,
  async headers() {
    return [{ source: "/:path*", headers: securityHeaders }];
  },
  // Every page here is per-user and dynamic, so classic dynamic rendering is simpler than Cache Components.
  cacheComponents: false,
  serverExternalPackages: ["@google/genai", "mammoth"],
  experimental: { serverActions: { bodySizeLimit: "20mb" } },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
