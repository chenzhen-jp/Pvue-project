/**
 * 图像处理API服务
 * 提供与后端图像处理服务交互的接口
 */

// 使用环境变量或默认值，从配置文件获取API基础URL
const BASE_URL = process.env.VUE_APP_API_BASE_URL || 'http://192.168.17.202:8000/api'; // 中间件代理地址

class ImageProcessingAPI {
  /**
   * 压缩图像
   * @param {string} base64Image - Base64编码的图像数据
   * @param {number} quality - 压缩质量 (1-100)
   * @returns {Promise<Object>} 压缩结果
   */
  async compressImage(base64Image, quality = 85) {
    try {
      const response = await fetch(`${BASE_URL}/compress/image`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          image: base64Image,
          quality: quality
        })
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      return await response.json();
    } catch (error) {
      console.error('Error compressing image:', error);
      throw error;
    }
  }

  /**
   * 处理图像（如边缘检测等）
   * @param {string} base64Image - Base64编码的图像数据
   * @returns {Promise<Object>} 处理结果
   */
  async processImage(base64Image) {
    try {
      const response = await fetch(`${BASE_URL}/process/image`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          image: base64Image
        })
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      return await response.json();
    } catch (error) {
      console.error('Error processing image:', error);
      throw error;
    }
  }

  /**
   * 检查服务健康状态
   * @returns {Promise<Object>} 健康检查结果
   */
  async healthCheck() {
    try {
      const response = await fetch(`${BASE_URL}/health`);

      if (!response.ok) {
        throw new Error(`Health check failed! status: ${response.status}`);
      }

      return await response.json();
    } catch (error) {
      console.error('Error checking service health:', error);
      throw error;
    }
  }

  /**
   * 将File对象转换为Base64
   * @param {File} file - 文件对象
   * @returns {Promise<string>} Base64编码的图像数据
   */
  async fileToBase64(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.readAsDataURL(file);
      reader.onload = () => {
        // 移除data URL前缀，只保留Base64部分
        const base64 = reader.result.split(',')[1];
        resolve(base64);
      };
      reader.onerror = error => reject(error);
    });
  }

  /**
   * 将Canvas转换为Base64
   * @param {HTMLCanvasElement} canvas - Canvas元素
   * @returns {string} Base64编码的图像数据
   */
  canvasToBase64(canvas) {
    return canvas.toDataURL('image/jpeg').split(',')[1];
  }
}

// 创建单例实例
const imageProcessingAPI = new ImageProcessingAPI();
export default imageProcessingAPI;