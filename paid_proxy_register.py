#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
付费代理自动注册程序
使用青果网络付费代理API，逐个测试并立即注册
IP时效1分钟，需要快速处理
"""
import os
import sys
import time
import random
import string
import json
import logging
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
from datetime import datetime
from urllib.parse import urlencode

import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

_log_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "paid_proxy_register.log")
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.FileHandler(_log_file, encoding="utf-8")]
)
logger = logging.getLogger(__name__)

# 配置信息
REGISTER_URL = "https://free.supxh.xin/register?code=JTWW7J"
ACCOUNTS_FILE = "accounts.json"
PASSWORD = "Abc123456!"
TEST_URL = "https://free.supxh.xin/register"  # 测试代理连通性的目标站
USED_IPS_FILE = "used_ips.txt"  # 记录已被注册过的IP，避免重复浪费

# 付费代理配置
# PROXY_API_BASE = "https://overseas.proxy.qg.net/get"
PROXY_API_BASE = "https://share.proxy.qg.net/get"
AUTH_KEY = "C7747CD3"
AUTH_PWD = "52BAB96AF90A"
CHROME_BIN = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


class PaidProxyRegister:
    def __init__(self):
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        }
        self._file_lock = threading.Lock()
        self._used_ips = self._load_used_ips()

    def _load_used_ips(self):
        """从文件加载已被注册过的IP集合"""
        ips = set()
        try:
            with open(USED_IPS_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    ip = line.strip().split(":")[0]
                    if ip:
                        ips.add(ip)
        except FileNotFoundError:
            pass
        if ips:
            logger.info(f"📋 已加载 {len(ips)} 个已用IP")
        return ips

    def _save_used_ip(self, proxy):
        """保存已被注册过的IP到文件（线程安全）"""
        ip = proxy.split(":")[0]
        with self._file_lock:
            if ip in self._used_ips:
                return
            self._used_ips.add(ip)
            with open(USED_IPS_FILE, "a", encoding="utf-8") as f:
                f.write(f"{proxy}\n")
        logger.info(f"📝 已记录已用IP: {proxy}")

    def is_ip_used(self, proxy):
        """检查代理IP是否已被注册过"""
        ip = proxy.split(":")[0]
        return ip in self._used_ips

    def fetch_single_proxy(self):
        """从付费接口获取单个代理"""
        params = {
            "key": AUTH_KEY,
            # "num": 1,
            # "area": "",
            # "isp": "",
            # "format": "txt",
            # "seq": r"\r\n",
            # "distinct": "false",
            # "keep_alive": 1
        }
        url = f"{PROXY_API_BASE}?{urlencode(params)}"
        logger.info(f"🔗 请求URL: {url}")
        
        try:
            # 禁用代理，直接连接API
            session = requests.Session()
            session.trust_env = False  # 忽略环境变量中的代理设置
            response = session.get(url, headers=self.headers, timeout=10, proxies={})
            logger.info(f"📊 响应状态码: {response.status_code}")
            logger.info(f"📄 响应内容: {response.text[:200]}")
            response.raise_for_status()
            
            # 尝试JSON解析
            try:
                data = response.json()
                if data.get("code") == "SUCCESS" and data.get("data"):
                    proxy_info = data["data"][0]
                    server = proxy_info.get("server")
                    if server and ":" in server:
                        logger.info(f"✅ 获取到付费代理: {server}")
                        return server
            except ValueError:
                # JSON解析失败，尝试文本格式
                text = response.text.strip()
                if ":" in text and len(text.split(":")) == 2:
                    logger.info(f"✅ 获取到付费代理(文本): {text}")
                    return text
                    
            logger.error("❌ 付费接口返回格式异常")
            return None
            
        except Exception as e:
            logger.error(f"❌ 获取付费代理失败: {e}")
            return None

    def test_proxy_quick(self, proxy, timeout=8):
        """快速测试代理是否能访问目标站（带账密认证）"""
        try:
            # 构造带账密的代理URL
            proxy_url = f"http://{AUTH_KEY}:{AUTH_PWD}@{proxy}"
            proxy_dict = {
                "http": proxy_url,
                "https": proxy_url
            }
            
            # 先测试目标网址连通性
            target_ok = self._test_target_connectivity(proxy_dict, timeout=5)
            
            start_time = time.time()
            session = requests.Session()
            session.trust_env = False  # 忽略系统代理设置
            response = session.get(
                TEST_URL,
                proxies=proxy_dict,
                timeout=timeout,
                headers=self.headers,
                allow_redirects=True
            )
            response_time = round(time.time() - start_time, 2)
            
            if response.status_code == 200 and len(response.text) > 500:
                logger.info(f"✅ 代理测试通过: {proxy} - {response_time}s (目标: {'✅' if target_ok else '❌'})")
                return True
            else:
                logger.warning(f"❌ 代理响应异常: {proxy} - 状态码:{response.status_code} (目标: {'✅' if target_ok else '❌'})")
                return False
                
        except Exception as e:
            logger.warning(f"❌ 代理测试失败: {proxy} - {str(e)}")
            return False

    def _test_target_connectivity(self, proxy_dict, timeout=5):
        """测试代理连接目标网址的连通性"""
        try:
            session = requests.Session()
            session.trust_env = False
            response = session.get(
                TEST_URL,
                proxies=proxy_dict,
                timeout=timeout,
                headers=self.headers,
                allow_redirects=True
            )
            return response.status_code == 200
        except Exception:
            return False

    def gen_username(self):
        """生成随机用户名：dk + 6位纯数字，总共8位"""
        suffix = ''.join(random.choices(string.digits, k=6))
        return "dk" + suffix

    def _create_proxy_auth_extension(self, proxy_host, proxy_port, username, password):
        """创建 Manifest V3 代理认证扩展，兼容 Chrome 146+
        
        仅通过扩展设置代理（chrome.proxy.settings.set），
        不再使用 --proxy-server 启动参数，避免双重代理冲突。
        """
        import tempfile

        ext_dir = tempfile.mkdtemp(prefix="proxy_auth_")

        manifest = {
            "version": "1.0.0",
            "manifest_version": 3,
            "name": "Proxy Auth",
            "permissions": ["proxy", "webRequest", "webRequestAuthProvider"],
            "host_permissions": ["<all_urls>"],
            "background": {"service_worker": "background.js"},
            "minimum_chrome_version": "108.0"
        }

        background_js = """
const PROXY_CONFIG = {
    mode: "pac_script",
    pacScript: {
        data: `function FindProxyForURL(url, host) {
            if (host === "localhost" || host === "127.0.0.1") {
                return "DIRECT";
            }
            return "PROXY %s:%s";
        }`
    }
};

chrome.proxy.settings.set({value: PROXY_CONFIG, scope: "regular"});

chrome.webRequest.onAuthRequired.addListener(
    (details, asyncCallback) => {
        if (details.isProxy) {
            asyncCallback({
                authCredentials: {
                    username: "%s",
                    password: "%s"
                }
            });
        } else {
            asyncCallback({});
        }
    },
    {urls: ["<all_urls>"]},
    ["asyncBlocking"]
);
""" % (proxy_host, proxy_port, username, password)

        with open(os.path.join(ext_dir, "manifest.json"), "w") as f:
            json.dump(manifest, f)
        with open(os.path.join(ext_dir, "background.js"), "w") as f:
            f.write(background_js)

        return ext_dir

    def create_driver(self, proxy, headless=False, use_auth=True):
        """创建带代理的浏览器实例。
        use_auth=True  → 付费代理，通过 Chrome 扩展注入账密认证（AUTH_KEY/AUTH_PWD）
        use_auth=False → 免费代理，直接 --proxy-server 无需认证
        """
        options = uc.ChromeOptions()

        chrome_bin = CHROME_BIN
        if os.path.exists(chrome_bin):
            options.binary_location = chrome_bin

        if headless:
            options.add_argument("--headless=new")

        if proxy:
            proxy_host, proxy_port = proxy.split(":")

            if use_auth:
                proxy_ext_dir = self._create_proxy_auth_extension(
                    proxy_host, int(proxy_port), AUTH_KEY, AUTH_PWD
                )
                options.add_argument(f"--load-extension={proxy_ext_dir}")
                options.add_argument("--ignore-certificate-errors-spki-list")
                options.add_argument("--ignore-ssl-errors")
                logger.info(f"🌐 浏览器使用代理(认证): {proxy}")
            else:
                options.add_argument(f"--proxy-server=http://{proxy}")
                logger.info(f"🌐 浏览器使用代理(免费): {proxy}")

        options.add_argument("--window-size=1280,800")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--ignore-certificate-errors")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--disable-features=IsolateOrigins,site-per-process")

        chromedriver_path = os.path.join(SCRIPT_DIR, "chromedriver-win64", "chromedriver.exe")
        driver_executable = chromedriver_path if os.path.exists(chromedriver_path) else None

        try:
            driver = uc.Chrome(
                options=options,
                driver_executable_path=driver_executable,
                version_main=146,
            )
            # 注入反检测脚本，隐藏 webdriver 标志
            driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
                "source": """
                    Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                    window.chrome = {runtime: {}};
                """
            })
            return driver
        except Exception as e:
            logger.error(f"❌ 创建浏览器失败: {e}")
            raise

    def _fill_input_react(self, driver, element, value):
        """向 React/Vue 受控输入框写入值并触发合成事件，防止框架重渲染时将值清空。

        Selenium send_keys 只操作 DOM，不经过框架的事件监听器，
        导致 React/Vue 的内部 state 未更新，组件重渲染时会用 state 覆盖回空值。
        此方法通过 nativeInputValueSetter + 合成 input/change 事件，
        让框架感知到值变化并更新 state，从而持久化输入内容。
        """
        driver.execute_script("""
            var el = arguments[0];
            var val = arguments[1];
            var nativeSetter = Object.getOwnPropertyDescriptor(
                window.HTMLInputElement.prototype, 'value'
            ).set;
            nativeSetter.call(el, val);
            el.dispatchEvent(new Event('input',  { bubbles: true }));
            el.dispatchEvent(new Event('change', { bubbles: true }));
        """, element, value)

    def _ensure_form_filled(self, driver, username, password):
        """检查表单是否被清空，如果被清空则重新填写"""
        try:
            username_el = None
            for sel in [
                "input[name='username']",
                "input[placeholder*='用户名']",
                "input[placeholder*='username' i]",
            ]:
                els = driver.find_elements(By.CSS_SELECTOR, sel)
                if els:
                    username_el = els[0]
                    break
            if not username_el:
                inputs = driver.find_elements(By.TAG_NAME, "input")
                text_inputs = [i for i in inputs if i.get_attribute("type") in ("text", "", None)]
                if text_inputs:
                    username_el = text_inputs[0]

            password_els = driver.find_elements(By.CSS_SELECTOR, "input[type='password']")

            refilled = False

            if username_el:
                current_user = username_el.get_attribute("value") or ""
                if current_user != username:
                    self._fill_input_react(driver, username_el, username)
                    refilled = True

            if password_els:
                for pwd_el in password_els:
                    current_pwd = pwd_el.get_attribute("value") or ""
                    if current_pwd != password:
                        self._fill_input_react(driver, pwd_el, password)
                        refilled = True

            invite_el = None
            for sel in [
                "input[placeholder*='邀请码']",
                "input[placeholder*='额外']",
                "input[placeholder*='额度']",
            ]:
                els = driver.find_elements(By.CSS_SELECTOR, sel)
                if els:
                    invite_el = els[0]
                    break
            if not invite_el:
                inputs = driver.find_elements(By.TAG_NAME, "input")
                text_inputs = [i for i in inputs if i.get_attribute("type") in ("text", "", None)]
                if len(text_inputs) >= 2:
                    invite_el = text_inputs[-1]

            if invite_el:
                current_invite = invite_el.get_attribute("value") or ""
                if "JTWW7J" not in current_invite:
                    self._fill_input_react(driver, invite_el, "JTWW7J")
                    refilled = True

            if refilled:
                logger.info("🔄 检测到表单被清空，已重新填写用户名/密码/邀请码")
        except Exception as e:
            logger.debug(f"表单检查异常: {e}")

    def _find_turnstile_via_cdp(self, driver):
        """用 CDP DOM.performSearch 穿透 closed shadow DOM 查找 Turnstile iframe。

        Cloudflare Turnstile 结构（双层闭合 Shadow DOM）：
          主页面 div (shadow host)
            └─ #shadow-root (closed)
                 └─ <iframe id="cf-chl-widget-xxxx" style="300x65px">
                      └─ body > #shadow-root (closed)
                           └─ div.cb-c > label.cb-lb > input[type="checkbox"]

        DOM.getBoxModel 返回文档坐标（不含视口滚动偏移），需减去 scrollX/Y
        才能转换为 Input.dispatchMouseEvent 所需的视口坐标。

        返回 {x, y, width, height}（视口坐标） 或 None。
        多条 CDP query 轮流尝试，应对 Cloudflare 更新 widget id/属性的情况。
        """
        # 按优先级依次尝试的 CDP 查询语句，覆盖不同 CF 版本
        cdp_queries = [
            "iframe[id^='cf-chl-widget']",
            "iframe[id*='turnstile']",
            "iframe[src*='challenges.cloudflare.com']",
            "iframe[title*='Widget containing a Cloudflare']",
            "iframe[title*='cloudflare']",
        ]
        scroll = None  # 延迟获取，避免重复执行 JS

        for query in cdp_queries:
            try:
                search = driver.execute_cdp_cmd("DOM.performSearch", {
                    "query": query,
                    "includeUserAgentShadowDOM": True,
                })
                count = search.get("resultCount", 0)
                search_id = search.get("searchId", "")
                if count == 0:
                    if search_id:
                        driver.execute_cdp_cmd("DOM.discardSearchResults", {"searchId": search_id})
                    continue

                logger.debug(f"CDP query '{query}' 命中 {count} 个节点")
                nodes = driver.execute_cdp_cmd("DOM.getSearchResults", {
                    "searchId": search_id, "fromIndex": 0, "toIndex": count
                })
                for node_id in nodes.get("nodeIds", []):
                    try:
                        try:
                            driver.execute_cdp_cmd("DOM.scrollIntoViewIfNeeded", {"nodeId": node_id})
                            time.sleep(0.2)
                        except Exception:
                            pass

                        box = driver.execute_cdp_cmd("DOM.getBoxModel", {"nodeId": node_id})
                        content = box["model"]["content"]
                        # content 是顺时针 quad：[x0,y0, x1,y1, x2,y2, x3,y3]
                        doc_x, doc_y = content[0], content[1]
                        w = content[2] - content[0]
                        h = content[5] - content[1]
                        if w > 10 and h > 10:
                            if scroll is None:
                                scroll = driver.execute_script(
                                    "return {x: window.scrollX, y: window.scrollY}"
                                )
                            vp_x = doc_x - scroll["x"]
                            vp_y = doc_y - scroll["y"]
                            driver.execute_cdp_cmd("DOM.discardSearchResults", {"searchId": search_id})
                            logger.debug(f"CDP 定位 Turnstile iframe: query='{query}', "
                                         f"size={int(w)}x{int(h)}, vp=({vp_x:.0f},{vp_y:.0f})")
                            return {"x": vp_x, "y": vp_y, "width": int(w), "height": int(h),
                                    "source": "cdp_shadow", "matchedBy": query}
                    except Exception:
                        pass
                driver.execute_cdp_cmd("DOM.discardSearchResults", {"searchId": search_id})
            except Exception as e:
                logger.debug(f"CDP query '{query}' 失败: {e}")
        return None

    def _cdp_mouse_click(self, driver, x, y):
        """模拟真实的鼠标点击序列：从周边位置移动进入 → 悬停 → 按下 → 抬起。
        
        关键修复：mousePressed 必须携带 buttons=1（左键掩码），否则 Chrome 新版
        不会向 iframe 内部转发该事件，导致 Turnstile 无法感知点击。
        """
        # 从当前位置附近随机起点移入，模拟真实鼠标轨迹
        start_x = x + random.randint(-60, -20)
        start_y = y + random.randint(-15, 15)
        mid_x = x + random.randint(-10, -3)
        mid_y = y + random.randint(-5, 5)

        for px, py in [(start_x, start_y), (mid_x, mid_y)]:
            driver.execute_cdp_cmd("Input.dispatchMouseEvent", {
                "type": "mouseMoved", "x": px, "y": py,
                "button": "none", "buttons": 0, "clickCount": 0,
            })
            time.sleep(random.uniform(0.03, 0.08))

        # 移动到目标
        driver.execute_cdp_cmd("Input.dispatchMouseEvent", {
            "type": "mouseMoved", "x": x, "y": y,
            "button": "none", "buttons": 0, "clickCount": 0,
        })
        time.sleep(random.uniform(0.10, 0.20))

        # 按下（buttons=1 表示左键持续按下状态，Chrome 新版必须）
        driver.execute_cdp_cmd("Input.dispatchMouseEvent", {
            "type": "mousePressed", "x": x, "y": y,
            "button": "left", "buttons": 1, "clickCount": 1,
        })
        time.sleep(random.uniform(0.08, 0.15))

        # 抬起（buttons=0 表示已无键按下）
        driver.execute_cdp_cmd("Input.dispatchMouseEvent", {
            "type": "mouseReleased", "x": x, "y": y,
            "button": "left", "buttons": 0, "clickCount": 1,
        })

    def _click_turnstile_checkbox(self, driver):
        """点击 Turnstile checkbox。

        Turnstile iframe 藏在双层 closed shadow DOM 内，普通 DOM 查询无法穿透。
        多级回退查找策略（JS getBoundingClientRect 直接返回视口坐标，无需换算）：
        1. 标准容器 (.cf-turnstile / [data-sitekey] / [data-widget-id])
        2. 按 div 尺寸匹配 shadow host（放宽尺寸范围应对 CF 微调）
        3. CDP DOM.performSearch 穿透 closed shadow DOM（多条 query 轮询）
        找到后模拟完整鼠标路径：移入 → 悬停 → 按下(buttons=1) → 抬起(buttons=0)。
        """
        # 方式1 & 2: JS 查找（getBoundingClientRect = 视口坐标，直接可用）
        host_info = driver.execute_script("""
            // 方式1: 标准 Turnstile 容器属性
            var containers = document.querySelectorAll(
                '.cf-turnstile, [data-sitekey], [data-widget-id], [data-turnstile-widget-id]'
            );
            for (var i = 0; i < containers.length; i++) {
                var c = containers[i];
                var rect = c.getBoundingClientRect();
                if (rect.width >= 20 && rect.height >= 20) {
                    return {
                        x: rect.x, y: rect.y,
                        width: Math.round(rect.width),
                        height: Math.round(rect.height),
                        source: 'container'
                    };
                }
            }
            // 方式2: 尺寸匹配 shadow host
            // 放宽范围（250-330 x 48-90）应对 CF 不同版本微调，
            // 但仍排除含 input/button 的表单行 wrapper
            var divs = document.querySelectorAll('div');
            for (var i = 0; i < divs.length; i++) {
                var el = divs[i];
                var rect = el.getBoundingClientRect();
                var w = Math.round(rect.width), h = Math.round(rect.height);
                if (w >= 250 && w <= 330 && h >= 48 && h <= 90
                        && rect.y > 0 && rect.y < window.innerHeight) {
                    if (el.querySelectorAll('input, button, textarea, select').length > 0) {
                        continue;
                    }
                    return {
                        x: rect.x, y: rect.y,
                        width: w, height: h,
                        source: 'shadow_host_div',
                        matchedBy: 'size_approx_300x65'
                    };
                }
            }
            return null;
        """)

        # 方式3: CDP 穿透 closed shadow DOM（多条 query，坐标已在内部换算）
        if not host_info:
            host_info = self._find_turnstile_via_cdp(driver)

        if not host_info:
            return

        w = host_info["width"]
        h = host_info["height"]
        host_x = host_info["x"]
        host_y = host_info["y"]

        source = host_info.get("source", "container")
        matched_by = host_info.get("matchedBy", "")
        logger.info(f"🔍 发现 Turnstile 目标: "
                    f"size={w}x{h}, 视口坐标=({host_x:.0f},{host_y:.0f}), "
                    f"来源={source}" + (f", 匹配={matched_by}" if matched_by else ""))

        # Turnstile checkbox 圆圈：水平约在 widget 左侧 22-28px，垂直居中
        # 依次尝试三个横向偏移，增强对 CF 布局微调的容错性
        checkbox_offsets = [25, 22, 28]
        click_y = host_y + h / 2 + random.randint(-3, 3)

        for offset in checkbox_offsets:
            click_x = host_x + offset + random.randint(-2, 2)
            self._cdp_mouse_click(driver, click_x, click_y)
            logger.info(f"✅ CDP 点击 Turnstile checkbox: "
                        f"目标({w}x{h}), 视口坐标=({click_x:.0f},{click_y:.0f}), "
                        f"偏移=x+{offset}, 来源={source}")
            # 只做第一次点击；若首次点击后 token 未出现，等待循环会再次调用此函数
            break

        driver._turnstile_clicked_at = time.time()

    def wait_for_turnstile(self, driver, timeout=75, username=None, password=None):
        """等待 Turnstile 验证码自动完成，支持多次刷新重试，同时定时检查表单"""
        logger.info("⏳ 等待 Turnstile 验证码...")
        start = time.time()
        refresh_count = 0
        max_refreshes = 3
        last_log_time = 0
        last_form_check = 0

        while time.time() - start < timeout:
            # 检查 token 是否已生成
            try:
                for selector in [
                    "input[name='cf-turnstile-response']",
                    "input[name='turnstileToken']",
                    "input[name='token']",
                ]:
                    els = driver.find_elements(By.CSS_SELECTOR, selector)
                    for el in els:
                        token_val = el.get_attribute("value")
                        if token_val and len(token_val) > 10:
                            logger.info(f"✅ Turnstile token 已获取 (长度={len(token_val)})")
                            if username and password:
                                self._ensure_form_filled(driver, username, password)
                            return token_val
            except Exception:
                pass

            # 每5秒检查表单是否被清空，确保内容始终正确
            elapsed = int(time.time() - start)
            if username and password and elapsed - last_form_check >= 5:
                last_form_check = elapsed
                self._ensure_form_filled(driver, username, password)

            # 通过坐标点击 Turnstile checkbox（每5秒尝试一次）
            last_click = getattr(driver, '_turnstile_clicked_at', 0)
            if time.time() - last_click > 5:
                try:
                    self._click_turnstile_checkbox(driver)
                except Exception as e:
                    logger.warning(f"⚠️ Turnstile 点击异常: {e}")

            # 检测验证加载失败，尝试多种方式刷新
            try:
                body_text = driver.find_element(By.TAG_NAME, "body").text
                load_failed = any(kw in body_text for kw in [
                    "验证加载失败", "验证组件加载失败", "加载失败",
                    "challenge failed", "unable to load"
                ])

                if load_failed and refresh_count < max_refreshes:
                    refresh_count += 1
                    logger.warning(f"⚠️ 验证组件加载失败，第 {refresh_count}/{max_refreshes} 次刷新...")

                    clicked = False
                    for link_text in ["刷新", "重试", "retry", "refresh"]:
                        links = driver.find_elements(By.PARTIAL_LINK_TEXT, link_text)
                        if links:
                            links[0].click()
                            clicked = True
                            break
                    if not clicked:
                        for btn_text in ["刷新", "重试"]:
                            btns = driver.find_elements(By.XPATH, f"//button[contains(text(), '{btn_text}')]")
                            if btns:
                                btns[0].click()
                                clicked = True
                                break

                    if not clicked:
                        try:
                            driver.execute_script("""
                                if (window.turnstile) {
                                    var containers = document.querySelectorAll('.cf-turnstile, [data-sitekey]');
                                    containers.forEach(function(c) {
                                        var wid = c.getAttribute('data-widget-id');
                                        if (wid) { turnstile.reset(wid); }
                                        else { turnstile.render(c); }
                                    });
                                }
                            """)
                            logger.info("🔄 通过 JS 重新渲染 Turnstile")
                        except Exception:
                            pass

                    driver._turnstile_clicked_at = 0
                    time.sleep(5)
                    continue
            except Exception:
                pass

            if elapsed - last_log_time >= 10:
                last_log_time = elapsed
                logger.info(f"⏳ 等待 Turnstile 中... {elapsed}s / {timeout}s")
            time.sleep(1)

        logger.warning("❌ Turnstile 等待超时")
        return None

    def fill_form(self, driver, username, password, form_timeout=20):
        """填写注册表单"""
        logger.info("📝 等待注册表单渲染...")
        wait = WebDriverWait(driver, form_timeout)

        try:
            wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='password']")))
        except Exception:
            logger.error(f"❌ 等待 {form_timeout}s 后仍未找到表单元素")
            return False

        time.sleep(1)

        inputs = driver.find_elements(By.TAG_NAME, "input")
        logger.info(f"📋 页面上找到 {len(inputs)} 个 input 元素")

        # 查找用户名输入框
        username_el = None
        for sel in [
            "input[name='username']",
            "input[placeholder*='用户名']",
            "input[placeholder*='username' i]",
        ]:
            els = driver.find_elements(By.CSS_SELECTOR, sel)
            if els:
                username_el = els[0]
                break

        if not username_el:
            text_inputs = [i for i in inputs if i.get_attribute("type") in ("text", "", None)]
            if text_inputs:
                username_el = text_inputs[0]

        # 查找密码输入框
        password_els = driver.find_elements(By.CSS_SELECTOR, "input[type='password']")
        if len(password_els) < 1:
            logger.error("❌ 找不到密码输入框")
            return False

        if not username_el:
            logger.error("❌ 找不到用户名输入框")
            return False

        # 填写表单（使用 React/Vue 合成事件方式，防止框架重渲染时清空输入值）
        self._fill_input_react(driver, username_el, username)
        logger.info(f"✅ 已填写用户名: {username}")
        time.sleep(0.3)

        self._fill_input_react(driver, password_els[0], password)
        logger.info("✅ 已填写密码")
        time.sleep(0.3)

        if len(password_els) >= 2:
            self._fill_input_react(driver, password_els[1], password)
            logger.info("✅ 已填写确认密码")

        # 填写邀请码
        invite_el = None
        for sel in [
            "input[placeholder*='邀请码']",
            "input[placeholder*='额外']",
            "input[placeholder*='额度']",
        ]:
            els = driver.find_elements(By.CSS_SELECTOR, sel)
            if els:
                invite_el = els[0]
                break

        if not invite_el:
            text_inputs = [i for i in inputs if i.get_attribute("type") in ("text", "", None)]
            if len(text_inputs) >= 2:
                invite_el = text_inputs[-1]

        if invite_el:
            current_val = invite_el.get_attribute("value") or ""
            if "JTWW7J" not in current_val:
                self._fill_input_react(driver, invite_el, "JTWW7J")
                logger.info("✅ 已填写邀请码: JTWW7J")
            else:
                logger.info(f"✅ 邀请码已预填: {current_val}")

        time.sleep(0.5)
        return True

    def extract_dashboard_info(self, driver, page_text=None):
        """从 dashboard 页面提取账户信息"""
        import re
        info = {}

        if not page_text:
            try:
                page_text = driver.find_element(By.TAG_NAME, "body").text
            except Exception:
                page_text = ""

        # 提取 API Key
        sk_match = re.search(r'(sk-[A-Za-z0-9]{30,})', page_text)
        if sk_match:
            info["api_key"] = sk_match.group(1)
            logger.info(f"🔑 API Key: {info['api_key']}")

        # 提取 Base URL
        base_match = re.search(r'(https?://api\.[^\s]+)', page_text)
        if base_match:
            info["base_url"] = base_match.group(1)
            logger.info(f"🌐 Base URL: {info['base_url']}")

        # 提取邀请码
        invite_match = re.search(r'你的邀请码\s*\n?\s*([A-Z0-9]{4,})', page_text)
        if invite_match:
            info["invite_code"] = invite_match.group(1)
            logger.info(f"🎫 邀请码: {info['invite_code']}")

        # 提取额度
        quota_match = re.search(r'([\d,]+)\s*额度', page_text)
        if quota_match:
            info["quota"] = quota_match.group(1)
            logger.info(f"💰 额度: {info['quota']}")

        return info

    def save_account(self, username, password, proxy, extra_info=None):
        """保存账户信息（线程安全）"""
        account = {
            "username": username,
            "password": password,
            "registered_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "proxy": proxy,
            "method": "paid_proxy_auto"
        }
        if extra_info:
            account.update(extra_info)

        with self._file_lock:
            # 保存到 JSON
            try:
                with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
                    accounts = json.load(f)
            except Exception:
                accounts = []

            accounts.append(account)

            with open(ACCOUNTS_FILE, "w", encoding="utf-8") as f:
                json.dump(accounts, f, indent=2, ensure_ascii=False)

            # 同时追加到文本文件
            txt_file = "accounts.txt"
            with open(txt_file, "a", encoding="utf-8") as f:
                f.write("=" * 50 + "\n")
                f.write(f"注册时间: {account['registered_at']}\n")
                f.write(f"用户名:   {username}\n")
                f.write(f"密码:     {password}\n")
                if extra_info:
                    if "api_key" in extra_info:
                        f.write(f"API Key:  {extra_info['api_key']}\n")
                    if "base_url" in extra_info:
                        f.write(f"Base URL: {extra_info['base_url']}\n")
                    if "invite_code" in extra_info:
                        f.write(f"邀请码:   {extra_info['invite_code']}\n")
                    if "quota" in extra_info:
                        f.write(f"额度:     {extra_info['quota']}\n")
                f.write(f"代理:     {proxy}\n")
                f.write("=" * 50 + "\n\n")

        logger.info(f"💾 账户已保存到 {ACCOUNTS_FILE} 和 {txt_file}")

    def try_register_with_proxy(self, proxy, headless=False, use_auth=True):
        """使用指定代理执行注册。use_auth=False 时走免费代理模式（无账密）"""
        username = self.gen_username()
        driver = None

        try:
            logger.info(f"🚀 开始注册: {username} | 代理: {proxy}")
            driver = self.create_driver(proxy, headless=headless, use_auth=use_auth)
            driver.set_page_load_timeout(30)

            logger.info(f"🌐 访问注册页: {REGISTER_URL}")
            try:
                driver.get(REGISTER_URL)
            except Exception as e:
                logger.error(f"❌ 页面加载超时: {e}")
                return False

            # 等待 Cloudflare 挑战通过
            cf_passed = False
            for i in range(20):
                title = driver.title.lower()
                if "just a moment" not in title:
                    cf_passed = True
                    break
                logger.info(f"⏳ 等待 Cloudflare 挑战通过... ({i+1}/20)")
                time.sleep(2)

            if not cf_passed:
                logger.warning("⚠️ Cloudflare 挑战超时，尝试刷新...")
                driver.refresh()
                time.sleep(5)

            logger.info(f"📄 最终页面标题: {driver.title}")

            # 等待页面完全加载
            try:
                WebDriverWait(driver, 20).until(
                    lambda d: d.execute_script("return document.readyState") == "complete"
                )
            except Exception:
                logger.warning("⚠️ 页面 readyState 等待超时，继续尝试...")

            time.sleep(2)

            # 诊断 Cloudflare 验证资源是否可达
            try:
                cf_check = driver.execute_script("""
                    var r = {};
                    var iframes = document.querySelectorAll('iframe[src*="challenges.cloudflare.com"]');
                    r.iframeCount = iframes.length;
                    r.iframeSrcs = Array.from(iframes).map(f => f.src).slice(0, 3);
                    var containers = document.querySelectorAll('.cf-turnstile, [data-sitekey]');
                    r.containerCount = containers.length;
                    r.turnstileLoaded = typeof window.turnstile !== 'undefined';
                    // 检查容器内部的 iframe（Turnstile 动态创建的）
                    r.innerIframes = 0;
                    r.containerSizes = [];
                    containers.forEach(function(c) {
                        var rect = c.getBoundingClientRect();
                        r.containerSizes.push(Math.round(rect.width) + 'x' + Math.round(rect.height));
                        r.innerIframes += c.querySelectorAll('iframe').length;
                    });
                    // 检查所有 iframe 的 src 和 title
                    var allIframes = document.querySelectorAll('iframe');
                    r.allIframeCount = allIframes.length;
                    r.allIframeSrcs = Array.from(allIframes).map(f => (f.src || '').substring(0, 80)).slice(0, 5);
                    r.allIframeTitles = Array.from(allIframes).map(f => (f.title || '')).slice(0, 5);
                    r.allIframeSizes = Array.from(allIframes).map(function(f) {
                        var rect = f.getBoundingClientRect();
                        return Math.round(rect.width) + 'x' + Math.round(rect.height);
                    }).slice(0, 5);
                    return r;
                """)
                logger.info(f"🔍 Turnstile 诊断: "
                           f"cf-iframe={cf_check.get('iframeCount')}, "
                           f"container={cf_check.get('containerCount')}({cf_check.get('containerSizes', [])}), "
                           f"innerIframe={cf_check.get('innerIframes')}, "
                           f"allIframe={cf_check.get('allIframeCount')}, "
                           f"jsLoaded={cf_check.get('turnstileLoaded')}, "
                           f"srcs={cf_check.get('allIframeSrcs', [])}, "
                           f"titles={cf_check.get('allIframeTitles', [])}, "
                           f"sizes={cf_check.get('allIframeSizes', [])}")
            except Exception as e:
                logger.warning(f"⚠️ Turnstile 诊断失败: {e}")

            # 快速检测 Turnstile 组件，最多等 10 秒，避免浪费代理时间
            turnstile_ready = False
            for wait_round in range(5):
                elements = driver.find_elements(By.CSS_SELECTOR,
                    "iframe[src*='challenges.cloudflare.com'], "
                    "iframe[src*='turnstile'], "
                    ".cf-turnstile, "
                    "[data-sitekey], "
                    "[data-widget-id]")
                if elements:
                    logger.info(f"✅ 检测到 Turnstile 组件 ({len(elements)} 个)")
                    turnstile_ready = True
                    break
                # 检查是否有可见 iframe（非 1x1 跟踪像素）
                has_visible_iframe = driver.execute_script("""
                    var iframes = document.querySelectorAll('iframe');
                    for (var i = 0; i < iframes.length; i++) {
                        var rect = iframes[i].getBoundingClientRect();
                        if (rect.width > 10 && rect.height > 10) return true;
                    }
                    return false;
                """)
                if has_visible_iframe:
                    logger.info("✅ 检测到可见 iframe，视为 Turnstile 就绪")
                    turnstile_ready = True
                    break
                # Turnstile JS 已加载则无需刷新，直接进入等 token 阶段
                ts_loaded = driver.execute_script("return typeof window.turnstile !== 'undefined'")
                if ts_loaded:
                    logger.info("✅ Turnstile JS 已加载，跳过容器检测直接等待 token")
                    turnstile_ready = True
                    break
                time.sleep(2)

            if not turnstile_ready:
                logger.warning("⚠️ 未检测到 Turnstile，但继续填表尝试...")

            if not self.fill_form(driver, username, PASSWORD):
                logger.error("❌ 填写表单失败")
                return False

            token = self.wait_for_turnstile(driver, timeout=90, username=username, password=PASSWORD)
            if not token:
                logger.warning("⚠️ Turnstile 首次等待失败，刷新页面做最后尝试...")
                driver.refresh()
                time.sleep(5)
                if self.fill_form(driver, username, PASSWORD):
                    token = self.wait_for_turnstile(driver, timeout=60, username=username, password=PASSWORD)

            if not token:
                logger.warning("❌ Turnstile 验证最终未通过")
                try:
                    driver.save_screenshot(f"turnstile_fail_{username}.png")
                    # 记录失败时的网络请求日志
                    logs = driver.get_log("browser")
                    cf_errors = [l for l in logs if "challenge" in l.get("message", "").lower()
                                 or "cloudflare" in l.get("message", "").lower()
                                 or "400" in l.get("message", "").lower()]
                    if cf_errors:
                        logger.warning(f"🔍 浏览器相关错误日志: {cf_errors[:5]}")
                except Exception:
                    pass
                return False

            # 查找并点击提交按钮
            submit_el = None
            buttons = driver.find_elements(By.TAG_NAME, "button")
            for btn in buttons:
                btn_text = btn.text.strip()
                btn_type = btn.get_attribute("type")
                if any(kw in btn_text for kw in ["注册", "领取", "Register", "Sign"]):
                    submit_el = btn
                elif btn_type == "submit" and not submit_el:
                    submit_el = btn

            if submit_el:
                is_disabled = submit_el.get_attribute("disabled")
                if is_disabled:
                    logger.warning(f"⚠️ 提交按钮处于禁用状态，跳过")
                    return False
                logger.info(f"👆 点击提交按钮: '{submit_el.text}'")
                driver.execute_script("arguments[0].scrollIntoView({block:'center'});", submit_el)
                time.sleep(0.5)
                driver.execute_script("arguments[0].click();", submit_el)
            else:
                logger.warning("⚠️ 找不到提交按钮，尝试 JS 提交")
                driver.execute_script("document.querySelector('form')?.submit()")

            # 轮询等待注册结果（页面跳转或弹窗提示），最多等30秒
            register_success = False
            for wait_i in range(30):
                time.sleep(1)
                try:
                    current_url = driver.current_url
                    page_text = driver.find_element(By.TAG_NAME, "body").text
                except Exception:
                    continue

                # 检查是否已跳转到 dashboard
                url_lower = current_url.lower()
                on_dashboard = any(kw in url_lower for kw in ["dashboard", "/home"]) and "register" not in url_lower
                has_apikey = "sk-" in page_text

                if on_dashboard or has_apikey:
                    logger.info("🎉 注册成功! 正在提取账户信息...")
                    account_info = self.extract_dashboard_info(driver, page_text)
                    self.save_account(username, PASSWORD, proxy, account_info)
                    register_success = True
                    break

                # 检查页面上的成功/失败提示（弹窗、toast等）
                if "注册成功" in page_text or "领取成功" in page_text:
                    logger.info("🎉 检测到注册成功提示，等待跳转...")
                    time.sleep(3)
                    try:
                        current_url = driver.current_url
                        page_text = driver.find_element(By.TAG_NAME, "body").text
                    except Exception:
                        pass
                    account_info = self.extract_dashboard_info(driver, page_text)
                    self.save_account(username, PASSWORD, proxy, account_info)
                    register_success = True
                    break

                if "已注册" in page_text or "已存在" in page_text or "当前网络已" in page_text:
                    logger.warning(f"⚠️ 该代理 IP 已被注册过: {proxy}")
                    self._save_used_ip(proxy)
                    return False

                if "请先完成验证" in page_text:
                    logger.warning("⚠️ Turnstile 验证未实际通过")
                    return False

                # 检查按钮是否还在 "注册中..." 状态，如果是则继续等待
                try:
                    buttons = driver.find_elements(By.TAG_NAME, "button")
                    still_loading = any("注册中" in (b.text or "") or "loading" in (b.get_attribute("class") or "").lower() for b in buttons)
                    if still_loading and wait_i % 5 == 4:
                        logger.info(f"⏳ 注册请求处理中... ({wait_i+1}s)")
                except Exception:
                    pass

            if not register_success:
                logger.warning("❓ 注册结果不明确（等待30s后仍未跳转）")
                try:
                    driver.save_screenshot(f"register_result_{username}.png")
                except Exception:
                    pass
                return False
            return True

        except Exception as e:
            logger.error(f"❌ 注册异常: {e}")
            if driver:
                try:
                    driver.save_screenshot("register_error.png")
                except Exception:
                    pass
            return False
        finally:
            if driver:
                try:
                    driver.quit()
                except Exception:
                    pass

    def _single_register_task(self, task_id, headless=False):
        """单次获取代理->测试->注册任务，供线程池调用。返回 True/False"""
        logger.info(f"[Worker-{task_id}] 🔄 开始获取代理...")

        proxy = self.fetch_single_proxy()
        if not proxy:
            logger.error(f"[Worker-{task_id}] ❌ 获取代理失败")
            time.sleep(3)
            return False

        if self.is_ip_used(proxy):
            logger.warning(f"[Worker-{task_id}] ⏭️ IP已被注册过，跳过: {proxy}")
            return False

        logger.info(f"[Worker-{task_id}] 🧪 测试代理连通性: {proxy}")
        if not self.test_proxy_quick(proxy):
            logger.warning(f"[Worker-{task_id}] ❌ 代理测试失败，跳过: {proxy}")
            time.sleep(1)
            return False

        logger.info(f"[Worker-{task_id}] ⚡ 代理测试通过，立即开始注册...")
        result = self.try_register_with_proxy(proxy, headless=headless)
        if result:
            logger.info(f"[Worker-{task_id}] 🎉 注册成功! 代理: {proxy}")
        else:
            logger.warning(f"[Worker-{task_id}] ❌ 注册失败: {proxy}")
            time.sleep(2)
        return result

    def run_auto_register(self, target_count=100, headless=False, max_workers=3):
        """主流程：多线程并发获取代理->测试->注册，无次数上限，直到完成目标为止"""
        success_count = 0
        attempt_count = 0
        consecutive_failures = 0  # 连续失败计数，用于自适应退避
        _counter_lock = threading.Lock()

        logger.info(f"🎯 目标注册数量: {target_count}")
        logger.info(f"🔑 使用付费代理: {AUTH_KEY}")
        logger.info(f"🧵 并发线程数: {max_workers}")
        logger.info(f"♾️  无次数上限，持续尝试直到完成目标")
        logger.info("=" * 60)

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {}

            # 持续循环，直到达成目标数量
            while success_count < target_count:
                # 补充任务：保持线程池中始终有 max_workers 个活跃任务
                needed = min(max_workers - len(futures), target_count - success_count - len(futures))
                while needed > 0:
                    attempt_count += 1
                    task_id = attempt_count
                    logger.info(f"\n📋 提交任务 #{task_id} (成功: {success_count}/{target_count}, 进行中: {len(futures)})")
                    future = executor.submit(self._single_register_task, task_id, headless)
                    futures[future] = task_id
                    needed -= 1

                if not futures:
                    # 极端情况：无任务也无法提交，短暂休眠后重试
                    time.sleep(2)
                    continue

                # 等待任意一个任务完成
                done_future = next(as_completed(futures))
                task_id = futures.pop(done_future)

                try:
                    result = done_future.result()
                    if result:
                        with _counter_lock:
                            success_count += 1
                        consecutive_failures = 0
                        logger.info(f"✅ 任务 #{task_id} 成功 (总成功: {success_count}/{target_count})")
                    else:
                        consecutive_failures += 1
                        logger.warning(f"❌ 任务 #{task_id} 失败 (连续失败: {consecutive_failures})")
                        # 连续失败较多时适当休眠，避免频繁消耗代理配额
                        if consecutive_failures >= 100:
                            wait_sec = min(consecutive_failures * 2, 60)
                            logger.warning(f"⚠️ 连续失败 {consecutive_failures} 次，休眠 {wait_sec}s 后继续...")
                            time.sleep(wait_sec)
                except Exception as e:
                    logger.error(f"❌ 任务 #{task_id} 异常: {e}")
                    consecutive_failures += 1

            # 等待剩余任务完成（不中断正在运行的注册）
            if futures:
                logger.info(f"⏳ 等待 {len(futures)} 个剩余任务完成...")
                for future in as_completed(futures):
                    task_id = futures[future]
                    try:
                        if future.result():
                            with _counter_lock:
                                success_count += 1
                            logger.info(f"✅ 任务 #{task_id} (收尾) 成功 (总成功: {success_count})")
                    except Exception as e:
                        logger.error(f"❌ 任务 #{task_id} (收尾) 异常: {e}")

        logger.info("\n" + "=" * 60)
        logger.info(f"🏁 注册完成: 成功 {success_count}/{target_count}, 总尝试 {attempt_count} 次")
        if success_count > 0:
            logger.info(f"📁 账户信息已保存到 {ACCOUNTS_FILE}")
        logger.info("=" * 60)

        return success_count


# ── 模块级便捷函数，供外部脚本直接调用 ──────────────────────────

_shared_registrar = None
_registrar_lock = threading.Lock()

def get_registrar() -> PaidProxyRegister:
    """获取全局共享的注册器实例（懒加载，线程安全）"""
    global _shared_registrar
    if _shared_registrar is None:
        with _registrar_lock:
            if _shared_registrar is None:
                _shared_registrar = PaidProxyRegister()
    return _shared_registrar


def register_with_proxy(proxy: str, headless: bool = False, use_auth: bool = True) -> bool:
    """
    便捷函数：传入代理 ip:port，立即执行自动注册并返回是否成功。

    参数:
        proxy     - 代理地址，格式 "ip:port"
        headless  - 是否无头模式
        use_auth  - True=付费代理(带账密扩展)  False=免费代理(直接--proxy-server)

    示例::
        from paid_proxy_register import register_with_proxy
        ok = register_with_proxy("1.2.3.4:8080", headless=True, use_auth=False)
    """
    return get_registrar().try_register_with_proxy(proxy, headless=headless, use_auth=use_auth)


def main():
    import argparse
    parser = argparse.ArgumentParser(description="付费代理自动注册程序")
    parser.add_argument("-n", "--count", type=int, default=10, help="目标注册数量 (默认 10)")
    parser.add_argument("-w", "--workers", type=int, default=3, help="并发线程数 (默认 3)")
    parser.add_argument("--headless", action="store_true", help="无头模式运行")
    args = parser.parse_args()

    print("🌐 付费代理自动注册程序")
    print(f"   API Key: {AUTH_KEY}")
    print(f"   目标数量: {args.count}")
    print(f"   并发线程: {args.workers}")
    print(f"   无头模式: {args.headless}")
    print("=" * 60)

    register = PaidProxyRegister()
    success_count = register.run_auto_register(
        target_count=args.count,
        headless=args.headless,
        max_workers=args.workers,
    )

    if success_count > 0:
        print(f"\n🎉 成功注册 {success_count} 个账号!")
    else:
        print(f"\n😞 没有成功注册任何账号")


if __name__ == "__main__":
    main()