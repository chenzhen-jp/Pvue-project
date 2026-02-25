const path = require('path');

module.exports = {
  devServer: {
    port: 8081, // 修改为新端口以避免冲突
    host: '0.0.0.0', // 允许外部访问
    client: {
      progress: false, // 减少进度输出
    },
    // 移除代理配置，直接通过中间件处理所有请求
    proxy: {}
  },
  configureWebpack: {
    resolve: {
      fallback: {
        path: require.resolve('path-browserify'),
        buffer: require.resolve('buffer'),
        stream: require.resolve('stream-browserify'),
        util: require.resolve('util'),
        url: require.resolve('url'),
        http: require.resolve('stream-http'),
        https: require.resolve('https-browserify'),
        zlib: require.resolve('browserify-zlib'),
        crypto: require.resolve('crypto-browserify'),
        vm: require.resolve('vm-browserify'),
      }
    }
  },
  chainWebpack: config => {
    // 移除 copy 插件的所有配置，因为我们现在直接使用 public 目录
    // 所有静态资源都放在 public 目录下，无需在构建时复制
    config.plugins.delete('copy');
  },
  // 配置公共路径，以便Cesium资源正确加载
  publicPath: './',
  outputDir: 'dist',
  assetsDir: 'static',
  lintOnSave: false,
  runtimeCompiler: true,
  // 优化构建性能
  parallel: false, // 关闭并行构建以避免Cesium资源复制冲突
};