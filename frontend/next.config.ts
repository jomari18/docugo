import type { NextConfig } from "next";

const isDev = process.env.NODE_ENV !== "production";

const nextConfig: NextConfig = isDev
  ? {
      // Local development: forward /api to the FastAPI server (Netlify does this in production).
      async rewrites() {
        return [{ source: "/api/:path*", destination: "http://127.0.0.1:8000/api/:path*" }];
      },
    }
  : { output: "export" };

export default nextConfig;
