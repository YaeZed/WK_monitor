import axios from "axios";

// 测试版本
const API_BASE_URL = "http://127.0.0.1:8000/api/v1";

// 正式版本
// const API_BASE_URL = "/api/v1";

/**
 * 获取指定IP的PLC状态
 * @param {string} ip - PLC的IP地址
 * @returns {Promise}
 */
export const getPlcStatus = (ip) => {
  return axios.get(`${API_BASE_URL}/plc/${ip}/status/`);
};

/**
 * 【已更新】向指定IP的PLC发送精细化控制指令
 * @param {string} ip - PLC的IP地址
 * @param {string} action - 控制指令 ('ENABLE_REMOTE', 'DISABLE_REMOTE', 'START_VALVE', 'STOP_VALVE')
 * @returns {Promise}
 */
export const controlPlc = (ip, action) => {
  console.log("发送控制指令:", { ip, action });
  return axios.post(`${API_BASE_URL}/plc/${ip}/control/`, { action });
};

/**
 * 获取粉尘浓度历史数据
 * @param {object} params - 查询参数对象 { plc_ip, start_date, end_date }
 * @returns {Promise}
 */
export const getHistoricalDustData = (params) => {
  const filteredParams = {};
  for (const key in params) {
    if (
      params[key] !== "" &&
      params[key] !== null &&
      params[key] !== undefined
    ) {
      filteredParams[key] = params[key];
    }
  }
  return axios.get(`${API_BASE_URL}/history/dust/`, { params: filteredParams });
};
