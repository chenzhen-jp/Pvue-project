<template>
  <section class="content-card left1">
    <h2 class="content-title">设备运行状态</h2>
    <!-- 状态指标网格，4x4布局 -->
    <div class="status-grid">
      <div 
        v-for="status in deviceStatus" 
        :key="status.id" 
        class="status-item"
      >
        <div class="status-name">{{ status.name }}</div>
        <div class="status-value">{{ status.value }}</div>
      </div>
    </div>
    
    <h2 class="content-title">报警信息</h2>
    <!-- 报警信息网格，2x3布局 -->
    <div class="alert-grid">
      <div 
        v-for="alert in alerts" 
        :key="alert.id" 
        class="alert-item"
      >
        <div class="status-name">{{ alert.name }}</div>
        <div class="status-value">{{ alert.value }}</div>
      </div>
    </div>
  </section>
</template>

<script>
export default {
  name: 'StatusSection',
  props: {
    deviceStatus: {
      type: Array,
      required: true
    },
    alerts: {
      type: Array,
      required: true
    }
  }
}
</script>


<style scoped>
/* 内容区通用卡片样式 */
.content-card {
  background-color: var(--card-bg);
  border-radius: 12px;
  border: 1px solid var(--border-color);
  padding: 25px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
  overflow: hidden;
  position: relative;
}

/* 内容区通用标题样式 */
.content-title {
  font-size: 26px;
  font-weight: 600;
  color: var(--primary-color);
  margin-bottom: 20px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--border-color);
}

/* 左1区域样式 */
.left1 {
  grid-column: 2;
  grid-row: 2;
  display: flex;
  flex-direction: column;
}

/* 设备运行状态网格 - 卡片间距20px */
.status-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  grid-template-rows: repeat(4, 1fr);
  gap: 20px;
  margin-bottom: 25px;
  flex: 1;
}

/* 状态指标标签样式 */
.status-item {
  background-color: #1a2238;
  border-radius: 10px;
  padding: 14px 10px;
  border-left: 4px solid var(--primary-color);
  transition: all 0.3s ease;
  height: 85px;
}

/* 状态指标悬停效果 */
.status-item:hover {
  transform: translateY(-3px);
  box-shadow: 0 5px 15px rgba(0, 0, 0, 0.2);
}

/* 状态指标名称样式 */
.status-name {
  font-size: 18px;
  color: var(--text-secondary);
  margin-bottom: 6px;
}

/* 状态指标值样式 */
.status-value {
  font-size: 22px;
  font-weight: 600;
  color: var(--text-primary);
}

/* 报警信息网格 - 卡片间距20px */
.alert-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  grid-template-rows: repeat(3, 1fr);
  gap: 20px;
  flex: 0 0 auto;
}

/* 报警信息标签样式 */
.alert-item {
  background-color: #2a1a2c;
  border-radius: 10px;
  padding: 14px 10px;
  border-left: 4px solid var(--danger-color);
  transition: all 0.3s ease;
  height: 85px;
}

/* 报警信息悬停效果 */
.alert-item:hover {
  transform: translateY(-3px);
  box-shadow: 0 5px 15px rgba(255, 71, 87, 0.2);
}

:root {
  --primary-color: #00d4ff;
  --secondary-color: #00ffaa;
  --danger-color: #ff4757;
  --warning-color: #ffa502;
  --success-color: #2ed573;
  --dark-bg: #0a0e17;
  --card-bg: #151b2d;
  --border-color: #2a3655;
  --text-primary: #e0e0e0;
  --text-secondary: #a0aec0;
  --spacing: 20px;
}
</style>