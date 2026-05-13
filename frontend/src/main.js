import { createApp } from "vue";
import App from "./App.vue";
import router from "./router";
//创建vue应用
const app = createApp(App);
// pinia
import { createPinia } from "pinia";

// element-plus
import ElementPlus from "element-plus";
import "element-plus/dist/index.css";
app.use(ElementPlus);

app.use(router);

// 创建 Pinia 实例
const pinia = createPinia();

app.use(pinia);
//挂载应用到app上
app.mount("#app");
