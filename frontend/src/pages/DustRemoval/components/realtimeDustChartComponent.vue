<template>
  <div ref="chartContainer" class="chart-container"></div>
</template>

<script setup>
import { ref, reactive, onMounted, onBeforeUnmount, nextTick } from "vue";
import * as echarts from "echarts";
import { getPlcStatus } from "@/api/plcService";

const chartContainer = ref(null);
let myChart = null;
let intervalId = null;
// --- 新增：用于监听尺寸变化的观察者 ---
let resizeObserver = null;

// ... (PLC_CONFIGS, MAX_DATA_LENGTH, chartOption 等配置保持不变)
const PLC_CONFIGS = [
  { ip: "10.1.206.142", name: "北一运输石门450m" },
  { ip: "10.1.208.60", name: "北1105运输顺槽610m" },
  { ip: "10.1.208.61", name: "北1105运输顺槽口" },
  { ip: "10.1.208.62", name: "北一运输石门一号联巷" },
];
const MAX_DATA_LENGTH = 100;
const lineColors = ["cyan", "green", "yellow", "pink"];
const chartOption = reactive({
  //   title: { text: "各设备粉尘浓度实时变化曲线", left: "center" },
  tooltip: { trigger: "axis" /* ... */ },
  legend: {
    data: PLC_CONFIGS.map((plc) => plc.name),
    bottom: 10,
    textStyle: {
      color: "#FFFFFF", // 将图例文字颜色设置为白色
    },
  },
  grid: { left: "3%", right: "4%", bottom: "10%", containLabel: true },
  xAxis: {
    type: "time",
    splitLine: { show: false },
    axisLabel: {
      color: "#FFFFFF", // 将图例文字颜色设置为白色
    },
  },
  yAxis: {
    type: "value",
    name: "浓度 (mg/m³)" /* ... */,
    nameTextStyle: {
      color: "#FFFFFF",
    },
    axisLabel: {
      color: "#FFFFFF", // 将图例文字颜色设置为白色
    },
    // --- 1. 修改：将 Y 轴的背景实线（splitLine）改为虚线 ---
    splitLine: {
      show: true,
      lineStyle: {
        type: "dashed",
        color: "#555", // (推荐)给虚线一个稍暗的颜色，在深色背景下不那么刺眼
      },
    },
    // --- 修改结束 ---
  },
  series: PLC_CONFIGS.map((plc, index) => ({
    name: plc.name,
    type: "line",
    showSymbol: false,
    smooth: true,
    data: [],
    color: lineColors[index], // <-- 关键修改在这里
  })),
});

// ... (fetchDataAndUpdateChart 方法保持不变)
const fetchDataAndUpdateChart = async () => {
  const fetchPromises = PLC_CONFIGS.map((plc) =>
    getPlcStatus(plc.ip)
      .then((response) => response.data)
      .catch((error) => {
        console.error(`获取PLC ${plc.name} (${plc.ip}) 数据失败:`, error);
        return null;
      })
  );
  const results = await Promise.all(fetchPromises);
  const now = new Date();
  results.forEach((data, index) => {
    const concentration = data ? data.dustConcentration : null;
    if (concentration !== null && concentration !== undefined) {
      const seriesData = chartOption.series[index].data;
      if (seriesData.length >= MAX_DATA_LENGTH) seriesData.shift();
      seriesData.push([now, concentration]);
    }
  });
  if (myChart) myChart.setOption(chartOption);
};

onMounted(() => {
  // 即使有了正确的CSS，保留nextTick依然是最佳实践
  nextTick(() => {
    if (chartContainer.value) {
      myChart = echarts.init(chartContainer.value);
      myChart.setOption(chartOption);
      intervalId = setInterval(fetchDataAndUpdateChart, 1000);

      // --- 核心改动：使用 ResizeObserver ---
      // 1. 创建一个观察者实例，回调函数是让echarts实例重新计算尺寸
      resizeObserver = new ResizeObserver(() => {
        myChart?.resize();
      });
      // 2. 让观察者监视图表的容器元素
      resizeObserver.observe(chartContainer.value);
    }
  });
});

onBeforeUnmount(() => {
  // 组件卸载前，停止定时器
  if (intervalId) clearInterval(intervalId);

  // --- 核心改动：停止观察并销毁实例 ---
  // 停止观察，释放资源
  if (resizeObserver) {
    resizeObserver.disconnect();
  }
  // 销毁echarts实例
  myChart?.dispose();
});
</script>

<style scoped>
/* 确保图表容器填满父级（即 sectionComponent 的 .section-content） */
.chart-container {
  width: 100%;
  height: 100%;
}
</style>
