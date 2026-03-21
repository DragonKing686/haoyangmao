# 自动注册脚本 - 教学演示项目

## 📚 项目说明

这是一个用于**教学目的**的自动注册脚本项目，通过浏览器自动化 + 代理 IP 池实现绕过网络限制的注册流程。

⚠️ **重要声明**: 本项目仅用于安全测试和教学目的，请遵守相关法律法规和网站服务条款。

---

## 🖥️ 环境要求

### 操作系统

- **主要支持**: Windows 10/11（项目内置 `chromedriver-win64/chromedriver.exe`）
- Linux / macOS 需要额外配置（见下方「其他设备部署」章节）

### Python

- Python **3.8+**（推荐 3.10 或 3.11）

### Google Chrome

> ⚠️ **Chrome 版本必须为 146**

项目内置的 ChromeDriver 版本为 `146.0.7680.80`，代码中也硬编码了 `version_main=146`。  
Chrome 版本与 ChromeDriver **必须匹配**，版本不对会导致浏览器无法启动。

- 下载 Chrome 146 历史版本：https://googlechromelabs.github.io/chrome-for-testing/
- 确认当前 Chrome 版本：地址栏输入 `chrome://version`

---

## 📁 项目结构

```
├── main.py                   # PyQt5 桌面管理台（推荐入口）
├── paid_proxy_register.py    # 付费代理自动注册（青果代理）
├── free_proxy_register.py    # 免费代理自动注册
├── browser_register.py       # 浏览器自动化注册脚本
├── auto_register.py          # HTTP 模式批量注册脚本
├── proxy_fetcher.py          # 免费代理获取器
├── register.py               # 单次注册工具
├── temp_email.py             # 临时邮箱工具
├── config.py                 # 全局配置
├── chromedriver-win64/
│   └── chromedriver.exe      # ChromeDriver 146（仅 Windows x64）
├── accounts.json             # 注册成功的账户记录
├── used_ips.txt              # 已消耗的代理 IP 记录
├── working_proxies.json      # 可用免费代理缓存
└── requirements.txt          # Python 依赖
```

---

## 🚀 快速开始（Windows）

### 1. 安装 Python 依赖

```bash
pip install -r requirements.txt
```

### 2. 确认 Chrome 版本为 146

地址栏打开 `chrome://version`，主版本号必须是 **146**。

### 3. 启动桌面管理台

```bash
python main.py
```

### 或直接运行命令行版本

```bash
# 付费代理注册（需配置青果代理 Key）
python paid_proxy_register.py

# 免费代理注册
python free_proxy_register.py

# 浏览器自动化注册（支持参数）
python browser_register.py -n 5 --refresh-proxy
```

---

## 🌐 其他设备部署注意事项

### Linux / macOS

1. **安装 Chrome 146**
   - Linux 下载 `.deb` / `.rpm` 包：https://googlechromelabs.github.io/chrome-for-testing/
   - macOS 下载 `.dmg`：同上

2. **替换 ChromeDriver**  
   内置的 `chromedriver-win64/chromedriver.exe` 只能在 Windows x64 上运行。  
   需要下载对应平台的 ChromeDriver 146，放到项目目录，并修改 `paid_proxy_register.py` 中的路径：

   ```python
   # paid_proxy_register.py 第 53 行 —— 修改 Chrome 可执行文件路径
   CHROME_BIN = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
   # Linux 示例：
   # CHROME_BIN = "/usr/bin/google-chrome"
   # macOS 示例：
   # CHROME_BIN = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

   # paid_proxy_register.py 第 296 行 —— 修改 ChromeDriver 路径
   chromedriver_path = os.path.join(SCRIPT_DIR, "chromedriver-win64", "chromedriver.exe")
   # Linux/macOS 示例（将 chromedriver 放到项目根目录）：
   # chromedriver_path = os.path.join(SCRIPT_DIR, "chromedriver")
   ```

3. **Linux 无界面服务器（headless 模式）**  
   需要安装 Chrome 的依赖库：
   ```bash
   sudo apt-get install -y libglib2.0-0 libnss3 libgconf-2-4 libfontconfig1 \
       libx11-6 libxcb1 libxcomposite1 libxdamage1 libxext6 libxfixes3 \
       libxrandr2 libxrender1 libxtst6 libatk1.0-0 libcups2 libdbus-1-3 \
       libexpat1 libgbm1
   ```
   同时在代码中启用 headless：
   ```python
   driver = create_driver(proxy, headless=True)
   ```

4. **macOS 权限问题**  
   首次运行 chromedriver 可能被系统拦截，需要手动放行：
   ```bash
   xattr -d com.apple.quarantine ./chromedriver
   ```

5. **PyQt5 GUI（main.py）在 Linux 服务器上不可用**  
   无桌面环境的服务器请直接运行命令行脚本，跳过 `main.py`。

---

## 🔧 配置说明

### 付费代理配置（paid_proxy_register.py）

```python
PROXY_API_BASE = "https://share.proxy.qg.net/get"   # 青果代理 API
AUTH_KEY  = "你的KEY"
AUTH_PWD  = "你的密码"
CHROME_BIN = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
```

### 注册目标配置（config.py）

```python
REGISTER_URL = "http://newapi.baosiapi.com"
AFF_CODE     = "ZE4P"
DEFAULT_PASSWORD = "Abc123456!"
BATCH_COUNT  = 5
```

---

## 📊 结果查看

注册成功的账户信息保存在 `accounts.json`：

```json
[
  {
    "username": "dk123456",
    "password": "Abc123456!",
    "registered_at": "2026-03-20 15:30:45",
    "proxy_used": "103.149.162.194:8080"
  }
]
```

---

## 🔍 故障排除

| 问题 | 原因 | 解决方法 |
|------|------|----------|
| `SessionNotCreatedException` | Chrome 版本与 ChromeDriver 不匹配 | 确认 Chrome 为 **146** 版本 |
| `chromedriver.exe not found` | 路径错误或非 Windows 系统 | 检查 `chromedriver-win64/` 目录，或替换对应平台的 chromedriver |
| 浏览器启动后立即崩溃 | headless 模式缺少系统库（Linux） | 安装 Chrome 依赖库（见上方 Linux 章节） |
| 代理获取失败 | 付费代理 Key 无效或余额不足 | 检查 `AUTH_KEY` / `AUTH_PWD` 配置 |
| PyQt5 导入失败 | 未安装 GUI 依赖 | `pip install PyQt5` |
| 注册被拦截 | 目标站点更新了反爬策略 | 检查 Turnstile / 验证码是否需要手动处理 |

---

## ⚠️ 注意事项

1. **法律合规**: 仅用于授权的安全测试
2. **Chrome 146 版本固定**: 不要随意升级 Chrome，否则需要同步更新 ChromeDriver
3. **代理质量**: 免费代理稳定性差，建议使用付费代理提高成功率
4. **频率控制**: 避免过于频繁的请求，防止 IP 被封
5. **数据安全**: `accounts.json` 包含账户信息，不要上传到公开仓库

---

## 📄 许可证

本项目仅用于教育目的，请遵守相关法律法规。
