import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: "http://localhost:8000/api/:path*",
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
