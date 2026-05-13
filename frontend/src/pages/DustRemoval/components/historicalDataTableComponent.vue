<template>
  <el-dialog
    v-model="dialogVisible"
    title="历史粉尘数据详情"
    width="70%"
    center
  >
    <el-table :data="data" stripe border height="60vh" style="width: 100%">
      <el-table-column
        prop="plc_name"
        label="设备名"
        width="180"
        align="center"
      />
      <el-table-column
        prop="plc_ip"
        label="设备地址"
        width="180"
        align="center"
      />
      <el-table-column label="粉尘浓度(mg/m³)" align="center">
        <template #default="scope">
          <span>{{ formatConcentration(scope.row) }}</span>
        </template>
      </el-table-column>
      <el-table-column
        prop="timestamp"
        label="记录时间"
        :formatter="formatTimestamp"
        align="center"
      />
      <el-table-column label="红外状态" align="center">
        <template #default>
          <el-tag type="success">正常</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="粉尘浓度传感器" align="center">
        <template #default>
          <el-tag type="success">正常</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="球阀状态" align="center">
        <template #default>
          <el-tag type="success">正常</el-tag>
        </template>
      </el-table-column>
    </el-table>

    <template #footer>
      <div class="dialog-footer">
        <el-input-number
          v-model="exportRowCount"
          :min="100"
          :step="100"
          :max="maxExportRows"
          step-strictly
        />
        <el-button type="primary" :icon="Download" @click="exportToExcel">
          打印
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed } from "vue";
import { ElMessage } from "element-plus";
import { Download } from "@element-plus/icons-vue";
import * as XLSX from "xlsx";
import { saveAs } from "file-saver";

// --- Props and Emits ---
const props = defineProps({
  modelValue: Boolean,
  data: Array,
});
const emit = defineEmits(["update:modelValue"]);

const dialogVisible = computed({
  get: () => props.modelValue,
  set: (val) => emit("update:modelValue", val),
});

// --- 核心改动：新增一个计算属性来安全地计算max值 ---
const maxExportRows = computed(() => {
  const dataLength = props.data?.length || 0;
  // 确保 max 的值至少为 100 (min的值)，从而避免冲突
  return Math.max(dataLength, 100);
});

const exportRowCount = ref(100);

const exportToExcel = () => {
  // ... exportToExcel 函数逻辑保持不变 ...
  if (!props.data || props.data.length === 0) {
    ElMessage.warning("没有可导出的数据。");
    return;
  }
  const dataToExport = props.data.slice(0, exportRowCount.value);
  const formattedData = dataToExport.map((row) => ({
    设备名: row.plc_name,
    设备地址: row.plc_ip,
    "粉尘浓度(mg/m³)": formatConcentration(row),
    记录时间: formatTimestamp(row, null, row.timestamp),
    红外状态: "正常",
    粉尘浓度传感器: "正常",
    球阀状态: "正常",
  }));
  const worksheet = XLSX.utils.json_to_sheet(formattedData);
  const workbook = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(workbook, worksheet, "历史数据");
  const excelBuffer = XLSX.write(workbook, { bookType: "xlsx", type: "array" });
  saveAs(
    new Blob([excelBuffer], { type: "application/octet-stream" }),
    "历史粉尘数据.xlsx"
  );
  ElMessage.success(`成功导出 ${dataToExport.length} 条数据！`);
};

// --- Helper Functions for Formatting ---
const formatTimestamp = (row, column, cellValue) => {
  if (!cellValue) return "";
  const date = new Date(cellValue);
  return date.toLocaleString();
};

const formatConcentration = (row) => {
  const value = row.concentration ?? row.avg_concentration;
  if (value !== null && value !== undefined) {
    return value.toFixed(2);
  }
  return "N/A";
};
</script>

<style scoped>
.dialog-footer {
  display: flex;
  justify-content: flex-end;
  align-items: center;
  gap: 10px;
}
</style>
