import { createRouter, createWebHistory } from "vue-router";
import DustRemovalPage from "@/pages/DustRemoval/DustRemovalPage.vue";

const routes = [
  {
    path: "/",
    redirect: "/DustRemovalPage",
  },
  {
    path: "/DustRemovalPage",
    name: "DustRemovalPage",
    component: DustRemovalPage,
  },
];

// 创建路由实例
const router = createRouter({
  history: createWebHistory(),
  routes,
});

// 导出路由实例
export default router;
