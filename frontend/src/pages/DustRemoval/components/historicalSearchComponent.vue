<template>
  <div class="historical-search-container">
    <el-form :model="queryParams" label-position="top" class="search-form">
      <el-form-item label="选择设备">
        <el-select
          v-model="queryParams.plc_ip"
          placeholder="所有设备"
          clearable
          style="width: 100%; padding: 0 70px"
        >
          <el-option
            v-for="plc in PLC_CONFIGS"
            :key="plc.ip"
            :label="plc.name"
            :value="plc.ip"
          />
        </el-select>
      </el-form-item>
      <el-form-item label="选择开始日期">
        <el-date-picker
          v-model="queryParams.start_date"
          type="date"
          placeholder="选择开始日期"
          style="width: 100%; padding: 0 70px"
          format="YYYY-MM-DD"
          value-format="YYYY-MM-DD"
        />
      </el-form-item>
      <el-form-item label="选择结束日期">
        <el-date-picker
          v-model="queryParams.end_date"
          type="date"
          placeholder="选择结束日期"
          style="width: 100%; padding: 0 70px"
          format="YYYY-MM-DD"
          value-format="YYYY-MM-DD"
        />
      </el-form-item>
      <el-form-item style="padding: 0 70px">
        <el-button
          type="primary"
          @click="handleSearch"
          :loading="isLoading"
          style="width: 100%"
        >
          {{ isLoading ? "查询中..." : "查询" }}
        </el-button>
      </el-form-item>
    </el-form>

    <historicalDataTable v-model="isTableVisible" :data="tableData" />
  </div>
</template>

<script setup>
import { reactive, ref } from "vue";
import { ElMessage } from "element-plus";
import { getHistoricalDustData } from "@/api/plcService";
// 2. 导入新的数据表格组件
import historicalDataTable from "./historicalDataTableComponent.vue"; // 确保路径正确

const PLC_CONFIGS = [
  { ip: "10.1.206.142", name: "北一运输石门450m" },
  { ip: "10.1.208.60", name: "北1105运输顺槽610m" },
  { ip: "10.1.208.61", name: "北1105运输顺槽口" },
  { ip: "10.1.208.62", name: "北一运输石门一号联巷" },
];

const queryParams = reactive({
  plc_ip: "",
  start_date: "",
  end_date: "",
});

const isLoading = ref(false);

// 3. 定义用于控制表格显示和存储表格数据的状态
const isTableVisible = ref(false);
const tableData = ref([]);

const handleSearch = async () => {
  isLoading.value = true;
  //   console.log("准备发起查询，参数为:", JSON.parse(JSON.stringify(queryParams)));

  try {
    const response = await getHistoricalDustData(queryParams);
    // console.log("查询成功! 返回数据:", response.data);

    // 4. 查询成功后，更新数据并显示弹窗
    if (response.data && response.data.length > 0) {
      tableData.value = response.data;
      isTableVisible.value = true;
    } else {
      // 可选：如果没查到数据，给一个提示
      ElMessage.warning("在选定范围内没有查询到任何数据。");
    }
  } catch (error) {
    console.error("查询失败:", error);
    ElMessage.error(
      `查询失败: ${error.response?.data?.detail || error.message}`
    );
  } finally {
    isLoading.value = false;
  }
};
</script>

<style scoped>
.historical-search-container {
  padding: 10px;
  width: 100%;
}
:deep(.el-form-item__label) {
  color: #ffffff !important; /* 使用 !important 确保最高优先级 */
}
</style>
