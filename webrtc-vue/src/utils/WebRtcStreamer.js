/**
 * Vue 版本的 WebRTC 流处理类
 */
export class WebRtcStreamer {
  constructor(videoElement, srvurl) {
    this.videoElement = videoElement;
    this.srvurl = srvurl || location.protocol + "//" + window.location.hostname + ":" + window.location.port;
    this.pc = null;
    this.mediaConstraints = { offerToReceiveAudio: true, offerToReceiveVideo: true };
    this.iceServers = null;
    this.earlyCandidates = [];
  }

  _handleHttpErrors(response) {
    if (!response.ok) {
      throw Error(response.statusText);
    }
    return response;
  }

  async connect(videourl, audiourl, options, localstream, prefmime) {
    
    // 防止重复连接
    if (this.pc && this.pc.connectionState !== 'closed') {
      return true;
    }
    
    this.disconnect();
    
    // 获取 ICE 服务器配置
    if (!this.iceServers) {
      try {
        const response = await fetch(this.srvurl + "/api/getIceServers");
        if (response.ok) {
          const iceServers = await response.json();
          this.iceServers = iceServers;
        } else {
          // 使用默认配置
          this.iceServers = { iceServers: [{ urls: "stun:stun.l.google.com:19302" }] };
        }
      } catch (error) {
        // 使用默认配置
        this.iceServers = { iceServers: [{ urls: "stun:stun.l.google.com:19302" }] };
      }
    }

    return this.onReceiveGetIceServers(this.iceServers, videourl, audiourl, options, localstream, prefmime);
  }

  disconnect() {
    if (this.videoElement?.srcObject) {
      const tracks = this.videoElement.srcObject.getTracks();
      tracks.forEach(track => {
        try {
          if (track.readyState === 'live') {
            track.stop();
          }
        } catch (e) {
          console.warn('Track stop error:', e);
        }
      });
      this.videoElement.srcObject = null;
    }
    
    if (this.pc) {
      // 检查连接是否已经关闭
      if (this.pc.signalingState !== 'closed') {
        // 在异步操作前保存peerid，以防this.pc在此期间被设为null
        const peerId = this.pc.peerid;
        
        // 尝试断开连接
        if (peerId) {
          // 使用setTimeout确保API调用不会阻塞断开过程
          setTimeout(() => {
            // 在回调中再次检查this.pc是否仍然存在，避免访问已销毁的对象
            if (this.pc && this.pc.peerid) {
              fetch(this.srvurl + "/api/hangup?peerid=" + this.pc.peerid)
                .catch(error => {
                  console.warn('Hangup request failed:', error);
                });
            }
          }, 0);
        }
        
        try {
          // 监听pc关闭事件，在关闭后再设为null
          this.pc.addEventListener('connectionstatechange', () => {
            if (this.pc && this.pc.connectionState === 'closed') {
              this.pc = null;
            }
          });
          
          this.pc.close();
        } catch (e) {
          this.pc = null;
        }
      } else {
        // 如果signalingState已经是closed，直接清空引用
        this.pc = null;
      }
    }
  }

  async onReceiveGetIceServers(iceServers, videourl, audiourl, options, stream, prefmime) {
    this.iceServers = iceServers;
    this.pcConfig = iceServers || { "iceServers": [{ urls: "stun:stun.l.google.com:19302" }] };
    
    try {
      this.createPeerConnection();

      let callurl = this.srvurl + "/api/call?peerid=" + this.pc.peerid + "&url=" + encodeURIComponent(videourl);
      if (audiourl) {
        callurl += "&audiourl=" + encodeURIComponent(audiourl);
      }
      if (options) {
        callurl += "&options=" + encodeURIComponent(options);
      }

      if (stream) {
        this.pc.addStream(stream);
      }

      // 清空早期候选
      this.earlyCandidates.length = 0;

      // 创建 Offer
      const sessionDescription = await this.pc.createOffer(this.mediaConstraints);

      // 如果指定了首选编解码器，则过滤
      if (prefmime != undefined) {
        // 设置首选编解码器
        let [prefkind] = prefmime.split('/');
        if (prefkind != "video" && prefkind != "audio") {
          prefkind = "video";
          prefmime = prefkind + "/" + prefmime;
        }
        sessionDescription.sdp = this.filterPreferredCodec(sessionDescription.sdp, prefmime);
      }

      await this.pc.setLocalDescription(sessionDescription);

      const response = await fetch(callurl, { 
        method: "POST", 
        body: JSON.stringify(sessionDescription) 
      });
      
      if (!response.ok) {
        // 检查是否是RTSP连接问题
        if (response.status === 500) {
          const responseText = await response.text();
          if (responseText.includes("Connection to server failed") || responseText.includes("Connection refused")) {
            throw new Error('RTSP流连接失败，请检查摄像头是否在线和网络连接是否正常');
          }
        }
        throw new Error(`call API 请求失败: ${response.status} ${response.statusText}`);
      }
      
      const dataJson = await response.json();
      await this.onReceiveCall(dataJson);

      return true;
    } catch (e) {
      this.disconnect();
      throw e;
    }
  }

  createPeerConnection() {
    this.pc = new RTCPeerConnection(this.pcConfig);
    let pc = this.pc;
    pc.peerid = Math.random();

    pc.onicecandidate = (event) => {
      if (event) { // 使用参数避免 ESLint 错误
        this.onIceCandidate(event);
      }
    };
    pc.onaddstream = (event) => {
      if (event) { // 使用参数避免 ESLint 错误
        this.onAddStream(event);
      }
    };
    pc.oniceconnectionstatechange = (event) => {
      if (event) { // 使用参数避免 ESLint 错误
        if (this.videoElement) {
          if (pc.iceConnectionState === "connected") {
            this.videoElement.style.opacity = "1.0";
          } else if (pc.iceConnectionState === "disconnected") {
            // 仅在状态真正变化时更新UI
            this.videoElement.style.opacity = "0.25";
          } else if ((pc.iceConnectionState === "failed") || (pc.iceConnectionState === "closed")) {
            // 仅在状态真正变化时更新UI
            this.videoElement.style.opacity = "0.5";
          } else if (pc.iceConnectionState === "new") {
            this.getIceCandidate();
          }
        }
      }
    };
    pc.onsignalingstatechange = (event) => {
      if (event) { // 使用参数避免 ESLint 错误
      }
    };
    pc.onconnectionstatechange = (event) => {
      if (event) { // 使用参数避免 ESLint 错误
      }
    };

    return pc;
  }

  onIceCandidate(event) {
    if (event && event.candidate) {
      // 检查this.pc是否存在且currentRemoteDescription存在
      if (this.pc && this.pc.currentRemoteDescription) {
        // 在调用addIceCandidate前再次确认this.pc和this.pc.peerid存在
        if (this.pc && this.pc.peerid) {
          this.addIceCandidate(this.pc.peerid, event.candidate);
        }
      } else if (this.pc) {
        // 如果currentRemoteDescription不存在，将候选者存储到早期候选列表
        this.earlyCandidates.push(event.candidate);
      }
    }
  }

  async addIceCandidate(peerid, candidate) {
    // 检查连接是否已经关闭
    if (!this.pc || this.pc.signalingState === 'closed') {
      // 如果连接已关闭，无需添加ICE候选者
      return;
    }
    
    try {
      await fetch(this.srvurl + "/api/addIceCandidate?peerid=" + peerid, { 
        method: "POST", 
        body: JSON.stringify(candidate) 
      });
    } catch (error) {
      // 检查连接是否已关闭，如果是则忽略错误
      if (this.pc && this.pc.signalingState !== 'closed') {
        console.error('Failed to add ICE candidate:', error);
      }
    }
  }

  onAddStream(event) {
    // 首先检查videoElement是否仍然存在
    if (!this.videoElement) {
      return;
    }
    
    this.videoElement.srcObject = event.stream;
    
    // 确保视频元素可见
    this.videoElement.style.visibility = 'visible';
    
    // 尝试播放
    const playPromise = this.videoElement.play();
    if (playPromise !== undefined) {
      playPromise.then(() => {
        // 播放成功
      }).catch(error => {
        // 在某些浏览器中，需要用户交互才能播放视频
        console.warn('Video play error:', error);
        
        // 再次尝试播放，但要确保videoElement仍然存在
        setTimeout(() => {
          if (this.videoElement && this.videoElement.srcObject) {
            const retryPlay = this.videoElement.play();
            if (retryPlay !== undefined) {
              retryPlay.catch(err => {
                // 不显示 'The play() request was interrupted by a new load request' 错误
                if (!err.message.includes('interrupted by a new load request')) {
                  console.warn('Retry play error:', err);
                }
              });
            }
          }
        }, 100);
      });
    }
  }

  async onReceiveCall(dataJson) {
    // 检查this.pc是否存在
    if (!this.pc) {
      console.warn('Peer connection not available when receiving call');
      return;
    }
    
    const descr = new RTCSessionDescription(dataJson);
    await this.pc.setRemoteDescription(descr);
    
    // 添加早期候选
    while (this.earlyCandidates.length) {
      // 在添加候选者前再次检查this.pc是否存在
      if (!this.pc) {
        console.warn('Peer connection destroyed before early candidates could be added');
        return;
      }
      const candidate = this.earlyCandidates.shift();
      this.addIceCandidate(this.pc.peerid, candidate);
    }
    
    this.getIceCandidate();
  }

  async getIceCandidate() {
    // 在调用API前检查this.pc和this.pc.peerid是否存在
    if (!this.pc || !this.pc.peerid) {
      console.warn('Peer connection not available for getting ICE candidate');
      return;
    }
    
    try {
      const response = await fetch(this.srvurl + "/api/getIceCandidate?peerid=" + this.pc.peerid);
      const dataJson = await this._handleHttpErrors(response).json();
      this.onReceiveCandidate(dataJson);
    } catch (error) {
      console.error('Failed to get ICE candidate:', error);
    }
  }

  onReceiveCandidate(dataJson) {
    // 检查this.pc是否存在以及连接状态
    if (!this.pc || !dataJson || this.pc.signalingState === 'closed') {
      return;
    }
    
    for (let i = 0; i < dataJson.length; i++) {
      // 在循环中也要检查this.pc是否存在和连接状态，因为可能在处理过程中被销毁
      if (!this.pc || this.pc.signalingState === 'closed') {
        return;
      }
      const candidate = new RTCIceCandidate(dataJson[i]);
      this.pc.addIceCandidate(candidate)
        .then(() => {
          // 成功添加候选者
        })
        .catch(error => {
          // 检查连接是否已关闭，如果是则忽略错误
          if (this.pc && this.pc.signalingState !== 'closed') {
            console.error('Error adding ICE candidate:', error);
          }
        });
    }
  }

  filterPreferredCodec(sdp, prefmime) {
    const lines = sdp.split('\n');
    const [prefkind, prefcodec] = prefmime.toLowerCase().split('/');
    let sdpSections = [];
    let currentSection = [];

    // 分组行
    lines.forEach(line => {
      if (line.startsWith('m=')) {
        if (currentSection.length) {
          sdpSections.push(currentSection);
        }
        currentSection = [line];
      } else {
        currentSection.push(line);
      }
    });
    sdpSections.push(currentSection);

    // 处理每个部分
    const processedSections = sdpSections.map(section => {
      const firstLine = section[0];
      if (!firstLine.startsWith('m=' + prefkind)) {
        return section.join('\n');
      }

      // 获取首选编解码器的负载类型
      const rtpLines = section.filter(line => line.startsWith('a=rtpmap:'));
      const preferredPayloads = rtpLines
          .filter(line => line.toLowerCase().includes(prefcodec))
          .map(line => line.split(':')[1].split(' ')[0]);

      if (preferredPayloads.length === 0) {
        return section.join('\n');
      }

      // 修改 m= 行，使其只包含首选负载类型
      const mLine = firstLine.split(' ');
      const newMLine = [...mLine.slice(0,3), ...preferredPayloads].join(' ');

      // 过滤相关属性
      const filteredLines = section.filter(line => {
        if (line === firstLine) return false;
        if (line.startsWith('a=rtpmap:')) {
          return preferredPayloads.some(payload => line.startsWith(`a=rtpmap:${payload}`));
        }
        if (line.startsWith('a=fmtp:') || line.startsWith('a=rtcp-fb:')) {
          return preferredPayloads.some(payload => line.startsWith(`a=${line.split(':')[0].split('a=')[1]}:${payload}`));
        }
        return true;
      });

      return [newMLine, ...filteredLines].join('\n');
    });

    return processedSections.join('\n');
  }

  // 测试连接到 webrtc-streamer 服务
  async testConnection() {
    try {
      const response = await fetch(this.srvurl + "/api/getIceServers");
      if (response.ok) {
        return true;
      } else {
        return false;
      }
    } catch (error) {
      // 为保持界面简洁，不显示 webrtc-streamer 服务不可用的错误提示
      // 仅在调试模式下记录错误
      if (process.env.NODE_ENV === 'development') {
        console.debug('WebRTC connection test failed:', error.message);
      }
      return false;
    }
  }
}