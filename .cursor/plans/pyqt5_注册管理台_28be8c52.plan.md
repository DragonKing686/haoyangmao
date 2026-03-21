---
name: PyQt5 注册管理台
overview: 在 `main.py` 中使用 PyQt5 构建一个 Windows 桌面可视化管理台，包含三个标签页分别对应付费代理注册、免费代理注册、单次注册三个模块，每个模块具备配置表单、一键启动/停止、实时日志、进度监控和失败原因统计功能。
todos:
  - id: install-dep
    content: 确认 PyQt5 已安装（pip install PyQt5）
    status: completed
  - id: scaffold-main
    content: 创建 main.py，搭建 QApplication + MainWindow + QTabWidget 骨架
    status: completed
  - id: log-handler
    content: 实现 GuiLogHandler（logging.Handler 子类）和信号桥接机制
    status: completed
  - id: worker-thread
    content: 实现 WorkerThread（QThread），包含 start/stop/progress/log 信号，以及 monkey-patch save_account 的进度感知逻辑
    status: completed
  - id: base-tab
    content: 实现 RegisterTab 基类（配置区 + 控制按钮 + 进度区 + 日志区 + 失败统计区）
    status: completed
  - id: paid-tab
    content: 实现 PaidProxyTab，填充付费代理专有配置项和默认值，连接 paid_proxy_register.py
    status: completed
  - id: free-tab
    content: 实现 FreeProxyTab，填充免费代理专有配置项和默认值，连接 free_proxy_register.py
    status: completed
  - id: single-tab
    content: 实现 SingleRegisterTab，填充单次注册配置项，连接 auto_register.py 的 register_single_account
    status: completed
  - id: failure-classifier
    content: 实现失败原因归类逻辑（关键词匹配 + QTableWidget 实时更新）
    status: completed
  - id: styling
    content: 添加 Qt StyleSheet 美化界面（深色/浅色主题、按钮样式、日志颜色区分）
    status: completed
isProject: false
---

# PyQt5 注册管理台 — 实施计划

## 整体架构

```mermaid
flowchart TD
    main["main.py 入口"] --> MainWindow
    MainWindow --> TabWidget["QTabWidget"]
    TabWidget --> Tab1["Tab 1: 付费代理注册\nPaidProxyTab"]
    TabWidget --> Tab2["Tab 2: 免费代理注册\nFreeProxyTab"]
    TabWidget --> Tab3["Tab 3: 单次注册\nSingleRegisterTab"]

    Tab1 --> Worker1["PaidWorker\nQThread"]
    Tab2 --> Worker2["FreeWorker\nQThread"]
    Tab3 --> Worker3["SingleWorker\nQThread"]

    Worker1 -->|"调用"| paid["paid_proxy_register.py\nrun_auto_register()"]
    Worker2 -->|"调用"| free["free_proxy_register.py\nrun()"]
    Worker3 -->|"调用"| single["auto_register.py\nregister_single_account()"]

    LogHandler["LogHandler\nlogging.Handler"] -->|"emit信号"| Tab1
    LogHandler -->|"emit信号"| Tab2
    LogHandler -->|"emit信号"| Tab3
```



## 核心设计原则

- **不修改现有脚本**：通过向各脚本的 `logger` 注入自定义 `LogHandler`，以及 monkey-patch `save_account`、`stop_event` 来感知进度
- **线程安全**：所有 UI 更新通过 Qt 信号槽机制从 `QThread` 传回主线程
- **默认值来自脚本常量**：表单默认值直接从各脚本导入，保持同步

## 文件结构

只新建 `main.py`（约 600-800 行），不新建其他文件。

## 每个 Tab 的布局（三个 Tab 结构相同）

```
┌──────────────────────────────────────────────────┐
│  ⚙ 配置区 (QGroupBox, 两列 QFormLayout)           │
│    注册URL / 密码 / 目标数量 / 并发数 / 超时 / 无头模式 │
│    付费代理Tab专有: AUTH_KEY / AUTH_PWD / Chrome路径│
│    免费代理Tab专有: 代理测试并发数 / 代理测试超时      │
├──────────────────────────────────────────────────┤
│  ▶ [一键启动]   ■ [一键停止]   状态: 空闲/运行中    │
├──────────────────────────────────────────────────┤
│  📊 进度区                                         │
│    进度条  已完成 X / 目标 Y                        │
│    ✅ 成功: N    ❌ 失败: N    🔄 进行中: N          │
├──────────────────────────────────────────────────┤
│  📋 实时日志 (QTextEdit, readonly, 自动滚底)        │
├──────────────────────────────────────────────────┤
│  📉 失败原因归类 (QTableWidget, 2列: 原因类型/次数)  │
│    代理连接失败 | 5次                              │
│    Turnstile超时 | 3次                            │
│    IP已使用 | 2次                                  │
└──────────────────────────────────────────────────┘
```

## 关键技术实现细节

### 1. LogHandler — 日志桥接

```python
class GuiLogHandler(logging.Handler):
    def __init__(self, signal):  # signal: pyqtSignal(str)
        super().__init__()
        self.signal = signal
    def emit(self, record):
        msg = self.format(record)
        self.signal.emit(msg)
```

注入到 `paid_proxy_register.logger` 和 `free_proxy_register.logger`。

### 2. WorkerThread — 后台执行

```python
class WorkerThread(QThread):
    log_signal = pyqtSignal(str)
    progress_signal = pyqtSignal(int, int)  # (success, fail)
    finished_signal = pyqtSignal()

    def run(self):
        # 注入 LogHandler 到目标脚本的 logger
        # monkey-patch save_account 以感知成功
        # 调用目标脚本的 run() / run_auto_register()
        pass
    
    def stop(self):
        # 设置目标脚本的 stop_event
        pass
```

### 3. 失败原因归类规则

从日志文本中匹配关键词并归类：

- `"代理连接失败"` / `"test_proxy"` → 代理不可用
- `"turnstile"` / `"Turnstile"` → Turnstile 验证超时
- `"IP已使用"` / `"is_ip_used"` → IP 重复
- `"register failed"` / `"注册失败"` → 注册请求失败
- 其他 → 未知错误

## 各 Tab 的配置项和默认值

**Tab 1 — 付费代理注册** (来自 `paid_proxy_register.py`)

- 注册URL: `https://free.supxh.xin/register?code=JTWW7J`
- 密码: `Abc123456!`
- 代理API: `https://share.proxy.qg.net/get`
- AUTH_KEY: `6DF1F065`
- AUTH_PWD: `4107A64F2843`
- Chrome路径: `C:\Program Files\Google\Chrome\Application\chrome.exe`
- ChromeDriver路径: `chromedriver-win64\chromedriver.exe`
- 目标数量: `100`，并发数: `3`，无头模式: 关

**Tab 2 — 免费代理注册** (来自 `free_proxy_register.py`)

- 测试URL: `https://free.supxh.xin/register`
- 目标数量: `100`，注册并发: `3`，测试并发: `80`，超时: `10`s

**Tab 3 — 单次注册** (来自 `auto_register.py`)

- 注册URL: `https://free.supxh.xin/register?code=JTWW7J`
- 密码: `Abc123456!`
- 注册数量: `1`（可填多个，顺序执行）
- 代理测试超时: `8`s

## 依赖安装

```bash
pip install PyQt5
```

