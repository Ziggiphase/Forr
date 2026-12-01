import type { NextConfig } from "next";

// Where the FastAPI backend lives. The browser only ever talks to this site; /api/* is passed on,
// so login cookies stay first-party. Set BACKEND_URL in Vercel (e.g. https://forr-backend.onrender.com).
const BACKEND_URL = (process.env.BACKEND_URL ?? "http://localhost:8000").replace(/\/$/, "");

const nextConfig: NextConfig = {
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: `${BACKEND_URL}/api/:path*`,
      },
    ];
  },
  // Old dashboard pages moved by the Site Blueprint (section 3). Temporary (307) until the revamp ships.
  async redirects() {
    return [
      { source: "/dashboard/profile", destination: "/dashboard/account", permanent: false },
      { source: "/dashboard/settings", destination: "/dashboard/account", permanent: false },
      { source: "/dashboard/faqs", destination: "/resources/help", permanent: false },
      { source: "/dashboard/billing", destination: "/dashboard", permanent: false },
    ];
  },
};

export default nextConfig;
