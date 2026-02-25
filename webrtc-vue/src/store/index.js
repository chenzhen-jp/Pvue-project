import { createStore } from 'vuex'
import FRONTEND_CONFIG from '@/config/frontend-config.js'

export default createStore({
  state: {
    streams: [],
    connections: {},
    layout: { rows: 2, cols: 2 },
    selectedStream: null,
    serverConfig: {
      url: webrtcConfig.url,  // 使用全局配置的 URL
      options: webrtcConfig.options,
      layoutextraoptions: webrtcConfig.layoutextraoptions,
      defaultvideostream: webrtcConfig.defaultvideostream
    },
    peerConnections: [],
    deviceStatus: [],
    telemetry: {},
    controlState: {
      hasControl: false,
      isEmergencyStopped: false,
      drivingMode: 'normal',
      controlMode: 'auto'
    },
    connectionStatus: { isConnected: false, reconnecting: false }  // 新增连接状态
  },
  mutations: {
    SET_STREAMS(state, streams) {
      state.streams = streams
    },
    ADD_STREAM(state, stream) {
      state.streams.push(stream)
    },
    REMOVE_STREAM(state, streamId) {
      state.streams = state.streams.filter(stream => stream.video !== streamId)
    },
    SET_LAYOUT(state, layout) {
      state.layout = layout
    },
    SET_SELECTED_STREAM(state, stream) {
      state.selectedStream = stream
    },
    SET_SERVER_CONFIG(state, config) {
      state.serverConfig = config
    },
    SET_PEER_CONNECTIONS(state, connections) {
      state.peerConnections = connections
    },
    ADD_PEER_CONNECTION(state, connection) {
      state.peerConnections.push(connection)
    },
    REMOVE_PEER_CONNECTION(state, peerId) {
      state.peerConnections = state.peerConnections.filter(conn => conn.peerid !== peerId)
    },
    SET_DEVICE_STATUS(state, status) {
      state.deviceStatus = status
    },
    SET_TELEMETRY(state, telemetry) {
      state.telemetry = telemetry
    },
    SET_CONTROL_STATE(state, controlState) {
      state.controlState = { ...state.controlState, ...controlState }
    },
    SET_CONNECTION_STATUS(state, statusObj) {
      if (typeof statusObj === 'object' && statusObj !== null) {
        // 如果传入的是对象，合并状态
        state.connectionStatus = {
          ...state.connectionStatus,
          ...statusObj
        };
      } else {
        // 如果传入的是简单值，直接赋值
        state.connectionStatus = statusObj;
      }
    }
  },
  actions: {
    async fetchStreams({ commit, state }) {
      const response = await fetch(`${state.serverConfig.url}/api/getMediaList`)
      const streams = await response.json()
      commit('SET_STREAMS', streams)
      return streams
    },
    async fetchVersion({ state }) {
      const response = await fetch(`${state.serverConfig.url}/api/version`)
      return await response.text()
    },
    async fetchPeerConnections({ commit, state }) {
      const response = await fetch(`${state.serverConfig.url}/api/getPeerConnectionList`)
      const connections = await response.json()
      commit('SET_PEER_CONNECTIONS', connections)
      return connections
    }
  },
  getters: {
    currentDeviceStatus: (state) => state.deviceStatus,
    currentDeviceTelemetry: (state) => state.telemetry,
    controlState: (state) => state.controlState,
    getConnectionStatus: (state) => state.connectionStatus
  },
  modules: {
  }
})