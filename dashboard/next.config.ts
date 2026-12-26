import type { NextConfig } from "next";
import { config } from "./src/config/environments";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  output: "standalone",
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${config.apiInternalUrl}/api/:path*` }];
  },
};

export default nextConfig;
