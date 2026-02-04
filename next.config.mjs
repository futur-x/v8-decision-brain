/** @type {import('next').NextConfig} */
const nextConfig = {
  experimental: {
    // 包含 skills 目录到 serverless 函数中
    outputFileTracingIncludes: {
      '/api/**/*': ['./skills/**/*'],
    },
    // 确保服务端可以访问这些文件
    serverComponentsExternalPackages: ['gray-matter', 'js-yaml'],
  },
};

export default nextConfig;
