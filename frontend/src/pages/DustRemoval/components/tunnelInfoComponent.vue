<template>
  <el-table
    :data="tableData"
    :style="{
      'max-width': '700px',
      '--el-table-bg-color': 'transparent',
      '--el-table-tr-bg-color': 'transparent',
      '--el-table-header-bg-color': 'transparent',
      '--el-table-row-hover-bg-color': 'rgba(0, 0, 0, 0.05)',
      '--el-table-stripe-bg-color': 'transparent',
      /* --- 以下是新增和修改的 --- */
      '--el-table-header-text-color': '#FFFFFF' /* 【新增】表头字体改为白色 */,
      '--el-table-row-hover-bg-color':
        'rgba(255, 255, 255, 0.1)' /* 【修改】悬停改为浅色 */,
    }"
    max-height="800px"
    class="transparent-table"
  >
    <el-table-column label="设备编号" align="center">
      <template #default="scope">
        <div style="color: white">
          <el-icon><Key /></el-icon>
          <span style="margin-left: 10px">{{ scope.row.plcId }}</span>
        </div>
      </template>
    </el-table-column>
    <el-table-column label="设备名称" width="200px" align="center">
      <template #default="scope">
        <el-popover effect="light" trigger="hover" placement="top" width="auto">
          <template #default>
            <div>名称: {{ scope.row.plcName }}</div>
            <div>IP地址: {{ scope.row.plcIP }}</div>
          </template>
          <template #reference>
            <el-tag
              style="
                color: aliceblue;
                background-color: rgba(0, 0, 0, 0.05);
                width: 180px;
                border: none;
              "
              >{{ scope.row.plcName }}</el-tag
            >
          </template>
        </el-popover>
      </template>
    </el-table-column>
    <el-table-column label="操作" align="center">
      <template #default="scope">
        <el-button
          type="text"
          style="color: white"
          size="small"
          @click="handleViewLane(scope.row)"
        >
          查看巷道
        </el-button>
      </template>
    </el-table-column>
    <el-table-column label="喷雾状态" align="center">
      <template #default="scope">
        <div>
          <el-tag
            :type="scope.row.valveStatus === '开启' ? 'success' : 'info'"
            effect="dark"
          >
            {{ scope.row.valveStatus || "未知" }}
          </el-tag>
        </div>
      </template>
    </el-table-column>
  </el-table>
</template>

<script setup name="tunnelInfoComponent">
import { Key } from "@element-plus/icons-vue";
import { ref, onMounted, onUnmounted } from "vue"; // 【新增】生命周期钩子
import { plcInfoDataStore, threeDModelDataStore } from "../../../store/store";
import { getPlcStatus } from "../../../api/plcService";

// Pinia Stores
const plcInfoStore = plcInfoDataStore();
const threeDModelStore = threeDModelDataStore();

// 【核心修改】将tableData设为ref，并从静态配置开始
const tableData = ref([
  {
    plcId: "1",
    plcName: "北一运输石门450m",
    plcIP: "10.1.206.142",
    valveStatus: "未知",
  },
  {
    plcId: "2",
    plcName: "北1105运输顺槽610m",
    plcIP: "10.1.208.60",
    valveStatus: "未知",
  },
  {
    plcId: "3",
    plcName: "北1105运输顺槽口",
    plcIP: "10.1.208.61",
    valveStatus: "未知",
  },
  {
    plcId: "4",
    plcName: "北一运输石门一号联巷",
    plcIP: "10.1.208.62",
    valveStatus: "未知",
  },
]);

let pollingIntervalId = null; // 用于存放定时器ID

// 【新增】轮询函数，更新整个列表的状态
const fetchAllPlcData = async () => {
  console.log("正在轮询所有PLC状态...");
  for (const plc of tableData.value) {
    try {
      const response = await getPlcStatus(plc.plcIP);
      // 更新列表中的对应项
      plc.valveStatus = response.data.valveStatus;
    } catch (error) {
      console.error(`获取PLC ${plc.plcIP} 数据失败:`, error);
      plc.valveStatus = "错误";
    }
  }
};

// 【核心修改】"查看巷道" 按钮的点击事件
const handleViewLane = async (row) => {
  try {
    // 1. 立即从接口获取最新的、完整的设备信息
    const response = await getPlcStatus(row.plcIP);

    // 2. 只需调用Pinia Action更新全局状态即可
    // Pinia内部的watch会自动处理动画的启停
    plcInfoStore.setCurrentPlcInfo(response.data);
  } catch (error) {
    console.error("查看巷道失败:", error);
    plcInfoStore.clearCurrentPlcInfo();
  }
};

// 【新增】组件挂载时启动轮询
onMounted(() => {
  fetchAllPlcData(); // 立即执行一次
  pollingIntervalId = setInterval(fetchAllPlcData, 5000); // 每5秒轮询一次
});

// 【新增】组件卸载时清除定时器，防止内存泄漏
onUnmounted(() => {
  if (pollingIntervalId) {
    clearInterval(pollingIntervalId);
  }
});
</script>
<style>
/*
  我们不再使用 :deep()，而是直接使用我们自定义的 .transparent-table 类。
  这会生成一个全局样式，但它被 .transparent-table 限制了范围，
  所以它只会影响这一个表格，同时优先级又足够高。
*/

/* 1. 针对表头 (th)，使其透明 */
.transparent-table th.el-table__cell {
  background-color: transparent !important;
}

/* 2. 针对所有数据单元格 (td)，使其透明 (同时覆盖奇数行和斑马纹) */
.transparent-table td.el-table__cell {
  background-color: transparent !important;
}

/* 3. 针对悬停行 (给一个半透明的悬停效果) */
.transparent-table .el-table__row:hover > td.el-table__cell {
  background-color: rgba(0, 0, 0, 0.05) !important;
}

/* 1. 针对表头 (th) 和 数据单元格 (td) */
.transparent-table th.el-table__cell,
.transparent-table td.el-table__cell {
  /* 增加行高 (通过 padding)，你可以按需修改 22px */
  padding-top: 18px !important;
  padding-bottom: 22px !important;

  /* 增大字体 (默认 14px)，你可以按需修改 16px */
  font-size: 18px !important;
}
.transparent-table .el-tag {
  font-size: 16px !important; /* 设置为你想要的大小 */

  /* el-tag 默认很矮，增大字体后需要撑开一点高度 */
  height: auto;
  min-height: 28px; /* 给一个最小高度，防止文字挤压 */
  line-height: 1.2;
}

/* 4. 针对“操作”列的 el-button */
.transparent-table .el-button {
  font-size: 16px !important; /* 设置为你想要的大小 */
}
</style>
