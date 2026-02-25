/**
 * 键盘控制安全验证工具
 * 确保所有键盘操作都建立在获取控制权和明确手动操作的基础上
 */

class KeyboardSecurityManager {
  constructor() {
    this.allowedKeys = new Set([
      'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight',
      'KeyW', 'KeyS', 'KeyA', 'KeyD'
    ]);
    
    this.requiredPermissions = {
      controlRights: false,     // 控制权
      manualMode: false,        // 手动模式
      deviceSelected: false,    // 设备已选择
      deviceConnected: false,   // 设备已连接
      emergencyStop: false      // 非急停状态
    };
    
    this.activeSessions = new Map(); // 跟踪活跃的键盘会话
    this.securityLog = [];           // 安全日志
  }

  /**
   * 验证键盘操作权限
   * @param {Object} context - 当前操作上下文
   * @returns {Object} 验证结果
   */
  validateKeyboardOperation(context) {
    const validation = {
      allowed: true,
      reasons: [],
      timestamp: new Date().toISOString()
    };

    // 检查控制权
    if (!context.hasControl) {
      validation.allowed = false;
      validation.reasons.push('未获取控制权');
    }

    // 检查手动模式
    if (context.controlMode !== 'manual') {
      validation.allowed = false;
      validation.reasons.push('未处于手动控制模式');
    }

    // 检查设备选择
    if (!context.selectedDeviceId) {
      validation.allowed = false;
      validation.reasons.push('未选择设备');
    }

    // 检查设备连接状态
    if (!context.isDeviceConnected) {
      validation.allowed = false;
      validation.reasons.push('设备未连接');
    }

    // 检查急停状态
    if (context.isEmergencyStopped) {
      validation.allowed = false;
      validation.reasons.push('设备处于急停状态');
    }

    // 记录验证结果
    this.logSecurityEvent('keyboard_validation', {
      ...validation,
      context: {
        hasControl: context.hasControl,
        controlMode: context.controlMode,
        selectedDeviceId: context.selectedDeviceId,
        isDeviceConnected: context.isDeviceConnected,
        isEmergencyStopped: context.isEmergencyStopped
      }
    });

    return validation;
  }

  /**
   * 检查按键是否被允许
   * @param {string} keyCode - 按键代码
   * @returns {boolean} 是否允许
   */
  isAllowedKey(keyCode) {
    return this.allowedKeys.has(keyCode);
  }

  /**
   * 开始键盘控制会话
   * @param {string} sessionId - 会话ID
   * @param {Object} context - 操作上下文
   */
  startKeyboardSession(sessionId, context) {
    const session = {
      id: sessionId,
      startTime: new Date().toISOString(),
      context: { ...context },
      keyPresses: [],
      isValid: this.validateKeyboardOperation(context).allowed
    };

    this.activeSessions.set(sessionId, session);
    this.logSecurityEvent('session_start', session);
  }

  /**
   * 记录按键操作
   * @param {string} sessionId - 会话ID
   * @param {Object} keyEvent - 按键事件
   */
  recordKeyPress(sessionId, keyEvent) {
    const session = this.activeSessions.get(sessionId);
    if (!session) return;

    const keyRecord = {
      keyCode: keyEvent.code,
      key: keyEvent.key,
      timestamp: new Date().toISOString(),
      allowed: this.isAllowedKey(keyEvent.code)
    };

    session.keyPresses.push(keyRecord);
    this.logSecurityEvent('key_press', { sessionId, ...keyRecord });
  }

  /**
   * 结束键盘控制会话
   * @param {string} sessionId - 会话ID
   */
  endKeyboardSession(sessionId) {
    const session = this.activeSessions.get(sessionId);
    if (!session) return;

    session.endTime = new Date().toISOString();
    session.duration = new Date(session.endTime) - new Date(session.startTime);

    this.logSecurityEvent('session_end', session);
    this.activeSessions.delete(sessionId);
  }

  /**
   * 获取安全统计信息
   * @returns {Object} 统计信息
   */
  getSecurityStats() {
    return {
      totalSessions: this.activeSessions.size,
      totalKeyPresses: Array.from(this.activeSessions.values())
        .reduce((sum, session) => sum + session.keyPresses.length, 0),
      allowedKeyPresses: Array.from(this.activeSessions.values())
        .flatMap(session => session.keyPresses)
        .filter(key => key.allowed).length,
      blockedKeyPresses: Array.from(this.activeSessions.values())
        .flatMap(session => session.keyPresses)
        .filter(key => !key.allowed).length,
      recentEvents: this.securityLog.slice(-10)
    };
  }

  /**
   * 记录安全事件
   * @param {string} eventType - 事件类型
   * @param {Object} eventData - 事件数据
   */
  logSecurityEvent(eventType, eventData) {
    const logEntry = {
      type: eventType,
      timestamp: new Date().toISOString(),
      data: eventData
    };

    this.securityLog.push(logEntry);

    // 限制日志大小
    if (this.securityLog.length > 1000) {
      this.securityLog = this.securityLog.slice(-500);
    }

    // 输出到控制台（开发环境）
    if (process.env.NODE_ENV === 'development') {
      console.log(`🔐 键盘安全日志 [${eventType}]:`, eventData);
    }
  }

  /**
   * 生成安全报告
   * @returns {string} 安全报告
   */
  generateSecurityReport() {
    const stats = this.getSecurityStats();
    const report = `
=== 键盘控制安全报告 ===
生成时间: ${new Date().toLocaleString()}
总会话数: ${stats.totalSessions}
总按键次数: ${stats.totalKeyPresses}
允许按键: ${stats.allowedKeyPresses}
阻止按键: ${stats.blockedKeyPresses}
允许率: ${(stats.allowedKeyPresses / Math.max(stats.totalKeyPresses, 1) * 100).toFixed(2)}%

最近事件:
${stats.recentEvents.map(event => 
  `${event.timestamp} [${event.type}] ${JSON.stringify(event.data)}`
).join('\n')}
========================
    `;
    return report;
  }
}

// 创建单例实例
const keyboardSecurity = new KeyboardSecurityManager();

export default keyboardSecurity;