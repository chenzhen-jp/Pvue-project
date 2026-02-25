/**
 * 日志管理工具
 */

// 清理日志文件，保留最近的N行
export function cleanupLogFile(filePath) {
  // 这个函数主要用于服务端环境
  // 在浏览器环境中，我们不能直接操作文件系统
}

// 限制内存中的日志数量
export class LogManager {
  constructor(maxEntries = 1000) {
    this.maxEntries = maxEntries;
    this.entries = [];
    this.originalConsoleLog = console.log;
    this.originalConsoleError = console.error;
    this.originalConsoleWarn = console.warn;
    this.originalConsoleInfo = console.info;
    
    this.setupLogging();
  }
  
  setupLogging() {
    const self = this;
    
    console.log = function(...args) {
      self.addLogEntry('log', args);
      self.originalConsoleLog.apply(console, args);
    };
    
    console.error = function(...args) {
      self.addLogEntry('error', args);
      self.originalConsoleError.apply(console, args);
    };
    
    console.warn = function(...args) {
      self.addLogEntry('warn', args);
      self.originalConsoleWarn.apply(console, args);
    };
    
    console.info = function(...args) {
      self.addLogEntry('info', args);
      self.originalConsoleInfo.apply(console, args);
    };
  }
  
  addLogEntry(level, message) {
    const timestamp = new Date().toISOString();
    const entry = { timestamp, level, message };
    
    this.entries.push(entry);
    
    // 保持日志条目数量在限制范围内
    if (this.entries.length > this.maxEntries) {
      this.entries = this.entries.slice(-this.maxEntries);
    }
  }
  
  getRecentLogs(count = 50) {
    return this.entries.slice(-count);
  }
  
  exportLogs() {
    return this.entries.map(entry => 
      `[${entry.timestamp}] ${entry.level.toUpperCase()}: ${entry.message.join(' ')}`
    ).join('\n');
  }
  
  clearLogs() {
    this.entries = [];
  }
  
  restoreConsole() {
    console.log = this.originalConsoleLog;
    console.error = this.originalConsoleError;
    console.warn = this.originalConsoleWarn;
    console.info = this.originalConsoleInfo;
  }
}

// 创建全局日志管理器实例
const logManager = new LogManager();
export default logManager;