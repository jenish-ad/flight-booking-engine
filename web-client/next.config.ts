import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Hide the "N" dev indicator. Compile and runtime errors still show.
  devIndicators: false,
};

export default nextConfig;
