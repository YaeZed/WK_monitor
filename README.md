# 矿井粉尘自动防控系统 (WK Monitor)

> 一套面向矿山工业场景的粉尘浓度实时监控与远程除尘控制平台，基于西门子 S7 PLC + Django + Vue 3 构建。

---

## 目录

- [项目简介](#项目简介)
- [系统架构](#系统架构)
- [功能特性](#功能特性)
- [技术栈](#技术栈)
- [目录结构](#目录结构)
- [快速开始](#快速开始)
  - [环境依赖](#环境依赖)
  - [后端部署](#后端部署)
  - [前端部署](#前端部署)
- [API 接口文档](#api-接口文档)
- [数据分层存储策略](#数据分层存储策略)
- [PLC 控制逻辑](#plc-控制逻辑)
- [运维与定时任务](#运维与定时任务)

---

## 项目简介

本系统针对矿井巷道除尘场景，实现了对多台西门子 S7 系列 PLC 设备的**实时数据采集**、**历史数据存储与查询**以及**远程球阀控制**。

系统采用前后端分离架构：
- **后端**：Django REST Framework，通过 snap7 库与 PLC 直接通信，并以 Redis 作为实时数据缓存与控制指令通道。
- **前端**：Vue 3 + ECharts，提供直观的巷道状态看板、粉尘浓度曲线、设备控制台等可视化界面。

目前接入的 PLC 设备覆盖以下巷道：

| PLC IP | 巷道名称 |
|---|---|
| 10.1.206.142 | 北一运输石门 450m |
| 10.1.208.60 | 北1105运输顺槽 610m |
| 10.1.208.61 | 北1105运输顺槽口 |
| 10.1.208.62 | 北一运输石门一号联巷 |

---

## 系统架构

```
┌─────────────────────────────────────────────────────┐
│                     前端 (Vue 3)                      │
│   看板 / 控制台 / 历史查询 / ECharts 实时曲线          │
└────────────────────┬────────────────────────────────┘
                     │ HTTP REST API
┌────────────────────▼────────────────────────────────┐
│              后端 (Django REST Framework)             │
│  ┌──────────────┐   ┌─────────────────────────────┐ │
│  │  API Views   │   │   PLC Poller (后台进程)      │ │
│  │  (实时/历史) │   │   (snap7 每5秒轮询 PLC)     │ │
│  └──────┬───────┘   └───────────┬─────────────────┘ │
│         │ 读写                   │ 读写               │
│  ┌──────▼───────────────────────▼─────────────────┐ │
│  │                 Redis (缓存层)                   │ │
│  │   实时粉尘浓度 / 阀门状态 / 控制指令队列         │ │
│  └──────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────┐   │
│  │             MySQL 数据库 (历史层)              │   │
│  │  DustReadingRaw / DustReadingMinute / Hour   │   │
│  └──────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────┘
                     │ snap7 (S7 协议)
┌────────────────────▼────────────────────────────────┐
│            西门子 S7 PLC 设备群                       │
│     粉尘传感器读数 / 球阀状态 / 远程控制写入           │
└─────────────────────────────────────────────────────┘
```

---

## 功能特性

### 实时监控
- 每 5 秒通过 snap7 轮询全部 PLC，读取粉尘浓度（MD140）、球阀状态（Q0.0）、自动/远程模式（M10.0 / DB15.X1.5）
- 实时数据存入 Redis，供 API 毫秒级响应前端查询

### 远程控制
- 支持四种精细化控制指令：
  - `ENABLE_REMOTE` — 切换 PLC 为远程手动模式
  - `DISABLE_REMOTE` — 退出远程模式，回归自动
  - `START_VALVE` — 在远程模式下开启球阀
  - `STOP_VALVE` — 关闭球阀
- 指令通过 Redis 传递给 Poller 进程，Poller 负责实际写入 PLC，有效隔离 API 与设备通信

### 历史数据查询
- 支持按 PLC IP、日期范围查询粉尘历史数据
- 智能分辨率策略：
  - ≤ 7 天：返回原始秒级数据
  - 7天 ~ 90天：返回分钟级聚合数据
  - > 90 天：返回小时级聚合数据
- 支持导出 Excel

### 前端可视化
- 三栏布局大屏：历史查询 + 报警信息 / 3D 巷道模型 + 设备控制台 / 设备信息 + 实时粉尘曲线
- ECharts 实时折线图，液态球图显示当前浓度
- 3D GLB 模型展示巷道除尘动画（three.js / model-viewer）

---

## 技术栈

| 层次 | 技术 |
|---|---|
| **前端框架** | Vue 3 + Vite |
| **前端状态管理** | Pinia |
| **前端路由** | Vue Router 4 |
| **图表库** | ECharts 5 + echarts-liquidfill |
| **UI 组件库** | Element Plus |
| **表格导出** | xlsx + file-saver |
| **后端框架** | Django 4.1 + Django REST Framework |
| **PLC 通信** | python-snap7 (西门子 S7 协议) |
| **实时缓存** | Redis |
| **数据库** | MySQL 8 |
| **跨域处理** | django-cors-headers |

---

## 目录结构

```
WK_monitor/
├── backend/                    # Django 后端
│   ├── WK_monitor/             # Django 项目配置
│   │   ├── settings.py         # 全局设置（数据库、CORS、时区等）
│   │   └── urls.py             # 主路由（前缀 /api/v1/）
│   ├── api/                    # 核心业务应用
│   │   ├── models.py           # 数据模型（Raw / Minute / Hour）
│   │   ├── views.py            # API 视图（状态/控制/历史查询）
│   │   ├── serializers.py      # 序列化器
│   │   ├── urls.py             # API 路由
│   │   └── management/
│   │       └── commands/
│   │           ├── start_plc_poller.py     # PLC 轮询后台服务
│   │           └── aggregate_dust_data.py  # 数据聚合定时任务
│   ├── adtest.py               # PLC 写入高级测试脚本
│   ├── test_control.py         # PLC 远程控制单元测试脚本
│   └── manage.py
└── frontend/                   # Vue 3 前端
    ├── src/
    │   ├── pages/
    │   │   └── DustRemoval/
    │   │       ├── DustRemovalPage.vue     # 主页面（三栏大屏布局）
    │   │       └── components/             # 页面子组件
    │   │           ├── deviceControlComponent.vue   # 设备控制台
    │   │           ├── realtimeDustChartComponent.vue # 实时粉尘曲线
    │   │           ├── historicalSearchComponent.vue  # 历史数据查询
    │   │           ├── tunnelInfoComponent.vue        # 设备信息
    │   │           ├── threeDModelComponent.vue       # 3D 模型展示
    │   │           ├── warningInfoComponent.vue       # 报警信息
    │   │           └── ...
    │   ├── components/
    │   │   ├── headerComponent.vue         # 全局页头
    │   │   └── selectComponent.vue         # PLC 选择组件
    │   ├── store/store.js                  # Pinia 状态仓库
    │   ├── router/                         # 路由配置
    │   └── api/                            # 前端 API 封装
    ├── package.json
    └── vite.config.js
```

---

## 快速开始

### 环境依赖

| 软件 | 版本要求 |
|---|---|
| Python | ≥ 3.9 |
| Node.js | ≥ 18 |
| MySQL | ≥ 8.0 |
| Redis | ≥ 6.0 |
| snap7 运行库 | 与 python-snap7 版本匹配 |

### 后端部署

**1. 安装 Python 依赖**

```bash
cd backend
pip install django djangorestframework django-cors-headers mysqlclient redis python-snap7
```

**2. 配置数据库**

在 MySQL 中创建数据库：
```sql
CREATE DATABASE wk CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

修改 `backend/WK_monitor/settings.py` 中的数据库密码（默认为 `root`）：
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'wk',
        'USER': 'root',
        'PASSWORD': 'your_password',  # 修改此处
        'HOST': 'localhost',
        'PORT': '3306',
    }
}
```

**3. 执行数据迁移**

```bash
python manage.py makemigrations
python manage.py migrate
```

**4. 启动 Django 开发服务器**

```bash
python manage.py runserver
```

后端 API 将运行在 `http://localhost:8000`。

**5. 启动 PLC 轮询后台服务**

在独立终端中运行（需要网络可达 PLC 设备）：
```bash
python manage.py start_plc_poller
```

### 前端部署

**1. 安装依赖**

```bash
cd frontend
npm install
```

**2. 启动开发服务器**

```bash
npm run dev
```

前端将运行在 `http://localhost:5173`，自动打开浏览器。

---

## API 接口文档

所有接口前缀为 `/api/v1/`。

### 获取 PLC 实时状态

```
GET /api/v1/plc/{plc_ip}/status/
```

**响应示例：**
```json
{
  "plcId": 2,
  "plcName": "北1105运输顺槽610m",
  "plcStatus": "运行中",
  "plcIP": "10.1.208.60",
  "applyScene": "降尘",
  "valveStatus": "开启",
  "dustConcentration": 12.56,
  "currentMode": "远程手动",
  "isAuto": false
}
```

### 发送控制指令

```
POST /api/v1/plc/{plc_ip}/control/
Content-Type: application/json

{
  "action": "ENABLE_REMOTE" | "DISABLE_REMOTE" | "START_VALVE" | "STOP_VALVE"
}
```

### 查询历史粉尘数据

```
GET /api/v1/history/dust/?plc_ip={ip}&start_date={YYYY-MM-DD}&end_date={YYYY-MM-DD}
```

系统将根据查询时间范围自动选择合适的数据分辨率（原始秒级 / 分钟级 / 小时级）。

---

## 数据分层存储策略

为平衡存储空间与查询精度，采用三层数据表：

| 数据表 | 粒度 | 保留时长 | 来源 |
|---|---|---|---|
| `DustReadingRaw` | 秒级（每5秒一条） | 48 小时 | PLC Poller 直接写入 |
| `DustReadingMinute` | 分钟级（avg/max/min） | 7 天 | 定时任务聚合 Raw 表 |
| `DustReadingHour` | 小时级（avg/max/min） | 永久保留 | 定时任务聚合 Minute 表 |

---

## PLC 控制逻辑

PLC 的 S7 地址映射关系：

| 地址 | 描述 | 读/写 |
|---|---|---|
| `MD140` (MK区, byte=140, size=4) | 粉尘浓度 REAL 值 (mg/m³) | 读 |
| `Q0.0` (PA区, byte=0, bit=0) | 球阀状态 | 读 |
| `M10.0` (MK区, byte=10, bit=0) | 自动运行状态 | 读 |
| `DB15.X1.5` (DB区, db=15, byte=1, bit=5) | 远程/自动模式切换 | 读/写 |
| `M14.5` (MK区, byte=14, bit=5) | 远程启动信号 | 写 |

控制流程：
1. 前端发送指令 → Django API 将指令写入 Redis（有效期 10 秒）
2. PLC Poller 在下一个轮询周期读取 Redis 指令
3. Poller 通过 snap7 执行"读-改-写"操作写入 PLC 相应地址
4. 指令执行后从 Redis 删除，避免重复执行

---

## 运维与定时任务

### 数据聚合任务

需要配置定时任务（推荐每天凌晨执行一次），将秒级原始数据聚合并清理：

```bash
python manage.py aggregate_dust_data
```

**Windows 任务计划程序示例：**
```
程序: python
参数: D:\path\to\backend\manage.py aggregate_dust_data
触发器: 每天 02:00
```

**Linux Crontab 示例：**
```cron
0 2 * * * /path/to/venv/bin/python /path/to/backend/manage.py aggregate_dust_data
```

### PLC 调试工具

项目提供两个独立的 PLC 测试脚本，无需启动完整后端即可使用：

```bash
# 测试远程控制写入（单方法）
python test_control.py 10.1.208.62 ON

# 高级写入测试（同时测试3种写法）
python adtest.py 10.1.208.62 REMOTE ON
python adtest.py 10.1.208.62 VALVE OFF
```

---

## 注意事项

- `settings.py` 中的 `SECRET_KEY` 和数据库密码为开发默认值，**生产部署前必须修改**。
- PLC Poller 需要与 PLC 设备在同一网络段，并确保 snap7 运行库已正确安装。
- Redis 默认连接 `localhost:6379`，生产环境请配置访问控制与持久化策略。
- `DEBUG = True` 仅供开发使用，生产环境请设置为 `False` 并配置 `ALLOWED_HOSTS`。
