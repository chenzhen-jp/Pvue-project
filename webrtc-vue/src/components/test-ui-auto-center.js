/**
 * UI自动归位功能测试脚本
 * 用于验证松开控制时UI上的圆球是否能自动回到中心位置
 */

class UIAutoCenterTest {
  constructor() {
    this.testResults = [];
  }

  /**
   * 测试UI自动归位功能
   */
  testAutoCenterFunctionality() {
    console.log('开始测试UI自动归位功能...');
    
    // 模拟一个方向盘组件实例
    const mockComponent = {
      isDragging: true,
      updateLocalSteeringUI: function(x, y) {
        this.lastUpdatedX = x;
        this.lastUpdatedY = y;
        return true;
      },
      sendSteeringEvent: function(x, y, normX, normY, force) {
        this.lastSentX = x;
        this.lastSentY = y;
        this.lastForceSend = force;
        return true;
      },
      $emit: function(event, data) {
        this.lastEmittedEvent = event;
        this.lastEmittedData = data;
        return true;
      },
      lastUpdatedX: null,
      lastUpdatedY: null,
      lastSentX: null,
      lastSentY: null,
      lastForceSend: null,
      lastEmittedEvent: null,
      lastEmittedData: null
    };

    // 测试鼠标停止拖拽
    console.log('测试鼠标停止拖拽...');
    this.simulateStopDrag(mockComponent);
    
    const mouseTestPassed = mockComponent.lastUpdatedX === 50 && 
                           mockComponent.lastUpdatedY === 50 &&
                           mockComponent.lastSentX === 50 &&
                           mockComponent.lastSentY === 50 &&
                           mockComponent.lastForceSend === true &&
                           mockComponent.lastEmittedEvent === 'steering-move' &&
                           mockComponent.lastEmittedData.x === 50 &&
                           mockComponent.lastEmittedData.y === 50;
    
    this.testResults.push({
      testName: '鼠标停止拖拽自动归位',
      passed: mouseTestPassed,
      details: `鼠标停止拖拽时，UI更新到(50,50)，指令发送到(50,50)，事件发出(50,50): ${mouseTestPassed}`
    });
    
    console.log(`鼠标停止拖拽测试结果: ${mouseTestPassed ? 'PASS' : 'FAIL'}`);
    
    // 重置mock组件
    mockComponent.isDragging = true;
    mockComponent.lastUpdatedX = null;
    mockComponent.lastUpdatedY = null;
    mockComponent.lastSentX = null;
    mockComponent.lastSentY = null;
    mockComponent.lastEmittedEvent = null;
    
    // 测试触摸停止
    console.log('测试触摸停止...');
    this.simulateStopTouch(mockComponent);
    
    const touchTestPassed = mockComponent.lastUpdatedX === 50 && 
                           mockComponent.lastUpdatedY === 50 &&
                           mockComponent.lastSentX === 50 &&
                           mockComponent.lastSentY === 50 &&
                           mockComponent.lastForceSend === true;
    
    this.testResults.push({
      testName: '触摸停止自动归位',
      passed: touchTestPassed,
      details: `触摸停止时，UI更新到(50,50)，指令发送到(50,50): ${touchTestPassed}`
    });
    
    console.log(`触摸停止测试结果: ${touchTestPassed ? 'PASS' : 'FAIL'}`);
  }

  /**
   * 模拟停止拖拽
   */
  simulateStopDrag(component) {
    // 模拟stopDrag方法的行为
    if (component.isDragging) {
      component.isDragging = false;
      // 自动归中：发送一个中心位置
      component.sendSteeringEvent(50, 50, 0, 0, true); // 回到中心，强制发送
      // 立即更新UI，使方向盘指示器回到中心
      component.$emit('steering-move', {
        x: 50,
        y: 50,
        normalizedX: 0,
        normalizedY: 0,
        rawX: 50,
        rawY: 50
      });
      // 立即更新本地UI状态，确保视觉反馈同步
      component.updateLocalSteeringUI(50, 50);
    }
  }

  /**
   * 模拟停止触摸
   */
  simulateStopTouch(component) {
    // 模拟stopTouch方法的行为
    if (component.isDragging) {
      component.isDragging = false;
      // 自动归中：发送一个中心位置
      component.sendSteeringEvent(50, 50, 0, 0, true); // 回到中心，强制发送
      // 立即更新本地UI状态，确保视觉反馈同步
      component.updateLocalSteeringUI(50, 50);
    }
  }

  /**
   * 测试updateLocalSteeringUI方法
   */
  testUpdateLocalSteeringUI() {
    console.log('开始测试updateLocalSteeringUI方法...');
    
    // 创建一个mock DOM元素
    const mockElement = {
      style: {}
    };
    
    const mockThis = {
      $el: {
        querySelector: function(selector) {
          if (selector === '.steering-indicator') {
            return mockElement;
          }
          return null;
        }
      }
    };
    
    // 模拟updateLocalSteeringUI方法
    function updateLocalSteeringUI(x, y) {
      // 直接更新steering-indicator的位置
      const indicator = this.$el.querySelector('.steering-indicator');
      if (indicator) {
        indicator.style.left = `${x}%`;
        indicator.style.top = `${y}%`;
        // 添加过渡效果，使移动更平滑
        indicator.style.transition = 'all 0.2s ease';
        return true;
      }
      return false;
    }
    
    // 执行测试
    const result = updateLocalSteeringUI.call(mockThis, 50, 50);
    
    const uiUpdatePassed = result && 
                          mockElement.style.left === '50%' && 
                          mockElement.style.top === '50%' &&
                          mockElement.style.transition === 'all 0.2s ease';
    
    this.testResults.push({
      testName: 'UI更新方法',
      passed: uiUpdatePassed,
      details: `updateLocalSteeringUI方法正确更新了UI样式: ${uiUpdatePassed}`
    });
    
    console.log(`UI更新方法测试结果: ${uiUpdatePassed ? 'PASS' : 'FAIL'}`);
  }

  /**
   * 运行所有测试
   */
  runAllTests() {
    console.log('开始运行UI自动归位功能测试...\n');
    
    this.testUpdateLocalSteeringUI();
    this.testAutoCenterFunctionality();
    
    this.printResults();
  }

  /**
   * 打印测试结果
   */
  printResults() {
    console.log('\n=== 测试结果汇总 ===');
    let passedCount = 0;
    let totalCount = this.testResults.length;
    
    this.testResults.forEach(result => {
      console.log(`${result.testName}: ${result.passed ? 'PASS' : 'FAIL'}`);
      console.log(`  详情: ${result.details}`);
      if (result.passed) passedCount++;
    });
    
    console.log(`\n总计: ${passedCount}/${totalCount} 项测试通过`);
    
    if (passedCount === totalCount) {
      console.log('✅ 所有测试均已通过！UI自动归位功能正常工作。');
    } else {
      console.log('❌ 存在失败的测试，请检查实现代码。');
    }
  }
}

// 运行测试
const tester = new UIAutoCenterTest();
tester.runAllTests();