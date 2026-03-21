#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
免费代理自动注册程序
职责：爬取免费代理 -> 测试连通性 -> 测通后立即调用 paid_proxy_register.register_with_proxy() 注册
注册逻辑完全复用 paid_proxy_register，无重复代码。
"""
import sys
import logging
import threading
import random
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

# 复用 paid_proxy_register 中的注册逻辑
from paid_proxy_register import register_with_proxy, get_registrar

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("free_proxy_register.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)

# ─── 配置 ────────────────────────────────────────────────
TEST_URL           = "https://free.supxh.xin/register"
TARGET_COUNT       = 100
PROXY_TEST_WORKERS = 80
REGISTER_WORKERS   = 3
PROXY_TEST_TIMEOUT = 10

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
}

FREE_PROXY_SOURCES = [
    {"name": "ProxyScrape HTTP",    "url": "https://api.proxyscrape.com/v2/?request=get&format=textplain&protocol=http&timeout=10000&country=all&ssl=all&anonymity=all"},
    {"name": "ProxyScrape SOCKS4",  "url": "https://api.proxyscrape.com/v2/?request=get&format=textplain&protocol=socks4&timeout=10000&country=all"},
    {"name": "ProxyScrape SOCKS5",  "url": "https://api.proxyscrape.com/v2/?request=get&format=textplain&protocol=socks5&timeout=10000&country=all"},
    {"name": "TheSpeedX HTTP",      "url": "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt"},
    {"name": "TheSpeedX SOCKS4",    "url": "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/socks4.txt"},
    {"name": "TheSpeedX SOCKS5",    "url": "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/socks5.txt"},
    {"name": "clarketm",            "url": "https://raw.githubusercontent.com/clarketm/proxy-list/master/proxy-list-raw.txt"},
    {"name": "roosterkid HTTPS",    "url": "https://raw.githubusercontent.com/roosterkid/openproxylist/main/HTTPS_RAW.txt"},
    {"name": "ShiftyTR HTTP",       "url": "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/http.txt"},
    {"name": "ShiftyTR HTTPS",      "url": "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/https.txt"},
    {"name": "ShiftyTR SOCKS4",     "url": "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/socks4.txt"},
    {"name": "ShiftyTR SOCKS5",     "url": "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/socks5.txt"},
    {"name": "monosans HTTP",       "url": "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt"},
    {"name": "monosans SOCKS4",     "url": "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks4.txt"},
    {"name": "monosans SOCKS5",     "url": "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks5.txt"},
    {"name": "hookzof SOCKS5",      "url": "https://raw.githubusercontent.com/hookzof/socks5_list/master/proxy.txt"},
    {"name": "mmpx12 HTTP",         "url": "https://raw.githubusercontent.com/mmpx12/proxy-list/master/http.txt"},
    {"name": "mmpx12 HTTPS",        "url": "https://raw.githubusercontent.com/mmpx12/proxy-list/master/https.txt"},
    {"name": "mmpx12 SOCKS4",       "url": "https://raw.githubusercontent.com/mmpx12/proxy-list/master/socks4.txt"},
    {"name": "mmpx12 SOCKS5",       "url": "https://raw.githubusercontent.com/mmpx12/proxy-list/master/socks5.txt"},
    {"name": "Zaeem20 HTTP",        "url": "https://raw.githubusercontent.com/Zaeem20/FREE_PROXY_LIST/master/http.txt"},
    {"name": "Zaeem20 HTTPS",       "url": "https://raw.githubusercontent.com/Zaeem20/FREE_PROXY_LIST/master/https.txt"},
    {"name": "Zaeem20 SOCKS4",      "url": "https://raw.githubusercontent.com/Zaeem20/FREE_PROXY_LIST/master/socks4.txt"},
    {"name": "Zaeem20 SOCKS5",      "url": "https://raw.githubusercontent.com/Zaeem20/FREE_PROXY_LIST/master/socks5.txt"},
    {"name": "sunny9577",           "url": "https://sunny9577.github.io/proxy-scraper/proxies.txt"},
    {"name": "proxy-list HTTP",     "url": "https://www.proxy-list.download/api/v1/get?type=http"},
    {"name": "proxy-list HTTPS",    "url": "https://www.proxy-list.download/api/v1/get?type=https"},
    {"name": "proxy-list SOCKS4",   "url": "https://www.proxy-list.download/api/v1/get?type=socks4"},
    {"name": "proxy-list SOCKS5",   "url": "https://www.proxy-list.download/api/v1/get?type=socks5"},
]


# ─── 代理格式验证 ─────────────────────────────────────────

def _is_valid(s: str) -> bool:
    if not s or s.startswith("#") or ":" not in s:
        return False
    try:
        ip, port = s.rsplit(":", 1)
        parts = ip.split(".")
        if len(parts) != 4:
            return False
        if not all(p.isdigit() and 0 <= int(p) <= 255 for p in parts):
            return False
        return port.isdigit() and 1 <= int(port) <= 65535
    except Exception:
        return False


# ─── 代理抓取 ─────────────────────────────────────────────

def _fetch_source(source: dict) -> list:
    try:
        resp = requests.get(source["url"], headers=HEADERS, timeout=15)
        if resp.status_code == 200:
            proxies = [l.strip() for l in resp.text.splitlines() if _is_valid(l.strip())]
            proxies = list(set(proxies))
            logger.info(f"✅ [{source['name']}] {len(proxies)} 个代理")
            return proxies
        logger.warning(f"⚠️ [{source['name']}] HTTP {resp.status_code}")
    except Exception as e:
        logger.warning(f"⚠️ [{source['name']}] 失败: {e}")
    return []


def fetch_all_proxies() -> list:
    """多线程并发抓取所有来源，返回去重后的代理列表"""
    logger.info("🌐 开始多线程抓取免费代理...")
    all_proxies: list = []
    lock = threading.Lock()

    def _fetch(src):
        result = _fetch_source(src)
        with lock:
            all_proxies.extend(result)

    with ThreadPoolExecutor(max_workers=15) as ex:
        ex.map(_fetch, FREE_PROXY_SOURCES)

    unique = list(set(all_proxies))
    logger.info(f"📊 共抓取到 {len(unique)} 个唯一代理")
    return unique


# ─── 代理连通性测试 ───────────────────────────────────────

def test_proxy(proxy: str) -> bool:
    """HTTP 请求目标注册站，验证代理可用"""
    try:
        session = requests.Session()
        session.trust_env = False
        resp = session.get(
            TEST_URL,
            proxies={"http": f"http://{proxy}", "https": f"http://{proxy}"},
            timeout=PROXY_TEST_TIMEOUT,
            headers=HEADERS,
            allow_redirects=True,
        )
        return resp.status_code == 200 and len(resp.text) > 500
    except Exception:
        return False


# ─── 主流程 ───────────────────────────────────────────────

def run(target_count: int = TARGET_COUNT, headless: bool = False, register_workers: int = REGISTER_WORKERS):
    """
    1. 并发抓取免费代理
    2. 80线程并发测试连通性
    3. 测通后立即调用 paid_proxy_register.register_with_proxy(use_auth=False) 注册
    """
    registrar = get_registrar()   # 共享注册器实例（加载已用IP等状态）

    success_count = 0
    attempt_count = 0
    counter_lock  = threading.Lock()
    stop_event    = threading.Event()

    # ── 抓取代理 ──
    all_proxies = fetch_all_proxies()
    if not all_proxies:
        logger.error("❌ 未能获取到任何代理，退出")
        return 0

    before = len(all_proxies)
    all_proxies = [p for p in all_proxies if not registrar.is_ip_used(p)]
    logger.info(f"🔍 过滤已用IP后剩余: {len(all_proxies)}/{before}")
    random.shuffle(all_proxies)

    logger.info(f"🎯 目标注册: {target_count} 个")
    logger.info(f"🧪 代理测试并发: {PROXY_TEST_WORKERS} 线程")
    logger.info(f"🌐 注册并发浏览器: {register_workers}")
    logger.info("=" * 60)

    # 注册线程池（控制同时打开的浏览器数量）
    reg_pool = ThreadPoolExecutor(max_workers=register_workers, thread_name_prefix="Reg")

    def do_register(proxy: str, attempt_id: int):
        """测通即调：直接调用 paid_proxy_register 里的注册方法"""
        nonlocal success_count
        logger.info(f"🚀 [#{attempt_id}] 代理测通，立即注册: {proxy}")
        # use_auth=False → 免费代理，不走账密扩展
        ok = register_with_proxy(proxy, headless=headless, use_auth=False)
        with counter_lock:
            if ok:
                success_count += 1
                logger.info(f"🎉 [#{attempt_id}] 注册成功! 总成功: {success_count}/{target_count}")
                if success_count >= target_count:
                    stop_event.set()
            else:
                logger.warning(f"❌ [#{attempt_id}] 注册失败: {proxy}")

    # ── 并发测试，测通立即提交注册 ──
    total = len(all_proxies)
    tested_count = [0]
    test_lock = threading.Lock()

    def test_and_dispatch(proxy: str):
        nonlocal attempt_count
        if stop_event.is_set():
            return
        if registrar.is_ip_used(proxy):
            with test_lock:
                tested_count[0] += 1
            return

        ok = test_proxy(proxy)

        with test_lock:
            tested_count[0] += 1
            n = tested_count[0]
            if ok:
                logger.info(f"✅ 代理可用: {proxy}  [{n}/{total}]")
            elif n % 300 == 0:
                logger.info(f"⏳ 测试进度: {n}/{total}")

        if ok and not stop_event.is_set():
            with counter_lock:
                if success_count >= target_count:
                    stop_event.set()
                    return
                attempt_count += 1
                cur = attempt_count
            reg_pool.submit(do_register, proxy, cur)

    logger.info(f"🧪 启动 {PROXY_TEST_WORKERS} 线程并发测试 {total} 个代理...")
    with ThreadPoolExecutor(max_workers=PROXY_TEST_WORKERS) as test_pool:
        futs = {test_pool.submit(test_and_dispatch, p): p for p in all_proxies}
        for f in as_completed(futs):
            if stop_event.is_set():
                break
            try:
                f.result()
            except Exception:
                pass

    logger.info("🏁 代理测试完成，等待注册任务收尾...")
    reg_pool.shutdown(wait=True)

    logger.info("=" * 60)
    logger.info(f"🏁 完成: 成功 {success_count}/{target_count}，总尝试 {attempt_count} 次")
    logger.info("=" * 60)
    return success_count


def main():
    import argparse
    parser = argparse.ArgumentParser(description="免费代理自动注册程序")
    parser.add_argument("-n", "--count",   type=int, default=100, help="目标注册数量 (默认 100)")
    parser.add_argument("-w", "--workers", type=int, default=3,   help="并发注册浏览器数 (默认 3)")
    parser.add_argument("--headless", action="store_true",        help="无头模式")
    args = parser.parse_args()

    print("🌐 免费代理自动注册程序")
    print(f"   目标数量: {args.count}")
    print(f"   注册并发: {args.workers}")
    print(f"   无头模式: {args.headless}")
    print("=" * 60)

    result = run(target_count=args.count, headless=args.headless, register_workers=args.workers)
    print(f"\n{'🎉 成功注册 ' + str(result) + ' 个账号!' if result > 0 else '😞 没有成功注册任何账号'}")


if __name__ == "__main__":
    main()
