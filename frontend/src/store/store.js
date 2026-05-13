import { defineStore } from "pinia";
import { ref, watch } from "vue";
import { getPlcStatus } from "@/api/plcService"; // 导入API服务

// 3D模型数据存储 (无改动)
export const threeDModelDataStore = defineStore("threeDModelData", () => {
  // ... (代码无改动) ...
  const isActive = ref(false);
  const startAnimation = () => {
    if (!isActive.value) isActive.value = true;
  };
  const stopAnimation = () => {
    if (isActive.value) isActive.value = false;
  };
  return { isActive, startAnimation, stopAnimation };
});

// 巷道设备信息存储
export const plcInfoDataStore = defineStore("plcInfoData", () => {
  const currentPlcInfo = ref({
    plcId: null,
    plcName: "未选择",
    plcStatus: "未知",
    plcIP: "",
    applyScene: "",
    valveStatus: "未知",
    dustConcentration: null,
    currentMode: "自动模式",
  });

  const threeDModelStore = threeDModelDataStore();

  watch(
    () => currentPlcInfo.value.valveStatus,
    (newValveStatus) => {
      if (newValveStatus === "开启") {
        threeDModelStore.startAnimation();
      } else {
        threeDModelStore.stopAnimation();
      }
    },
    { immediate: true }
  );

  // Action: 更新当前PLC信息
  const setCurrentPlcInfo = (newInfo) => {
    currentPlcInfo.value = newInfo;
  };

  // Action: 清空信息
  const clearCurrentPlcInfo = () => {
    currentPlcInfo.value = {
      /* ... 初始状态 ... */
    };
  };

  // --- 【核心新增】 ---
  // Action: 立即刷新当前选中的PLC的状态
  const refreshCurrentPlcStatus = async () => {
    console.log("调用刷新函数");
    const currentIp = currentPlcInfo.value.plcIP;
    if (!currentIp) {
      console.log("Pinia: No PLC selected, skipping refresh.");
      return;
    }

    console.log(`Pinia: Force refreshing status for ${currentIp}...`);
    try {
      const response = await getPlcStatus(currentIp);
      // 直接用最新的数据更新状态
      console.log(response.data);
      setCurrentPlcInfo(response.data);
      console.log(`Pinia: Refresh successful for ${currentIp}.`);
    } catch (error) {
      console.error(`Pinia: Failed to refresh status for ${currentIp}:`, error);
    }
  };

  return {
    currentPlcInfo,
    setCurrentPlcInfo,
    clearCurrentPlcInfo,
    refreshCurrentPlcStatus, // 将新方法暴露出去
  };
});
