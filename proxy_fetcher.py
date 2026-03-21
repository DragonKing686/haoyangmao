#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
免费代理获取器
从多个免费代理网站获取最新的代理IP
"""

import requests
import time
import random
import json
import threading
from urllib.parse import urlencode
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

class ProxyFetcher:
    """免费代理获取器"""
    
    def __init__(self):
        self.proxy_sources = [
            {
                "name": "ProxyScrape HTTP",
                "url": "https://api.proxyscrape.com/v2/?request=get&format=textplain&protocol=http&timeout=10000&country=all&ssl=all&anonymity=all",
                "parser": "line_by_line"
            },
            {
                "name": "ProxyScrape SOCKS4",
                "url": "https://api.proxyscrape.com/v2/?request=get&format=textplain&protocol=socks4&timeout=10000&country=all",
                "parser": "line_by_line"
            },
            {
                "name": "ProxyScrape SOCKS5",
                "url": "https://api.proxyscrape.com/v2/?request=get&format=textplain&protocol=socks5&timeout=10000&country=all",
                "parser": "line_by_line"
            },
            {
                "name": "TheSpeedX HTTP",
                "url": "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
                "parser": "line_by_line"
            },
            {
                "name": "TheSpeedX SOCKS4",
                "url": "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/socks4.txt",
                "parser": "line_by_line"
            },
            {
                "name": "TheSpeedX SOCKS5",
                "url": "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/socks5.txt",
                "parser": "line_by_line"
            },
            {
                "name": "clarketm代理列表",
                "url": "https://raw.githubusercontent.com/clarketm/proxy-list/master/proxy-list-raw.txt",
                "parser": "line_by_line"
            },
            {
                "name": "roosterkid HTTPS",
                "url": "https://raw.githubusercontent.com/roosterkid/openproxylist/main/HTTPS_RAW.txt",
                "parser": "line_by_line"
            },
            {
                "name": "ShiftyTR HTTP",
                "url": "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/http.txt",
                "parser": "line_by_line"
            },
            {
                "name": "ShiftyTR HTTPS",
                "url": "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/https.txt",
                "parser": "line_by_line"
            },
            {
                "name": "ShiftyTR SOCKS4",
                "url": "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/socks4.txt",
                "parser": "line_by_line"
            },
            {
                "name": "ShiftyTR SOCKS5",
                "url": "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/socks5.txt",
                "parser": "line_by_line"
            },
            {
                "name": "monosans HTTP",
                "url": "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt",
                "parser": "line_by_line"
            },
            {
                "name": "monosans SOCKS4",
                "url": "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks4.txt",
                "parser": "line_by_line"
            },
            {
                "name": "monosans SOCKS5",
                "url": "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks5.txt",
                "parser": "line_by_line"
            },
            {
                "name": "hookzof SOCKS5",
                "url": "https://raw.githubusercontent.com/hookzof/socks5_list/master/proxy.txt",
                "parser": "line_by_line"
            },
            {
                "name": "mmpx12 HTTP",
                "url": "https://raw.githubusercontent.com/mmpx12/proxy-list/master/http.txt",
                "parser": "line_by_line"
            },
            {
                "name": "mmpx12 HTTPS",
                "url": "https://raw.githubusercontent.com/mmpx12/proxy-list/master/https.txt",
                "parser": "line_by_line"
            },
            {
                "name": "mmpx12 SOCKS4",
                "url": "https://raw.githubusercontent.com/mmpx12/proxy-list/master/socks4.txt",
                "parser": "line_by_line"
            },
            {
                "name": "mmpx12 SOCKS5",
                "url": "https://raw.githubusercontent.com/mmpx12/proxy-list/master/socks5.txt",
                "parser": "line_by_line"
            },
            {
                "name": "Zaeem20 HTTP",
                "url": "https://raw.githubusercontent.com/Zaeem20/FREE_PROXY_LIST/master/http.txt",
                "parser": "line_by_line"
            },
            {
                "name": "Zaeem20 HTTPS",
                "url": "https://raw.githubusercontent.com/Zaeem20/FREE_PROXY_LIST/master/https.txt",
                "parser": "line_by_line"
            },
            {
                "name": "Zaeem20 SOCKS4",
                "url": "https://raw.githubusercontent.com/Zaeem20/FREE_PROXY_LIST/master/socks4.txt",
                "parser": "line_by_line"
            },
            {
                "name": "Zaeem20 SOCKS5",
                "url": "https://raw.githubusercontent.com/Zaeem20/FREE_PROXY_LIST/master/socks5.txt",
                "parser": "line_by_line"
            },
            {
                "name": "sunny9577 HTTP",
                "url": "https://sunny9577.github.io/proxy-scraper/proxies.txt",
                "parser": "line_by_line"
            },
            {
                "name": "proxy-list.download HTTP",
                "url": "https://www.proxy-list.download/api/v1/get?type=http",
                "parser": "line_by_line"
            },
            {
                "name": "proxy-list.download HTTPS",
                "url": "https://www.proxy-list.download/api/v1/get?type=https",
                "parser": "line_by_line"
            },
            {
                "name": "proxy-list.download SOCKS4",
                "url": "https://www.proxy-list.download/api/v1/get?type=socks4",
                "parser": "line_by_line"
            },
            {
                "name": "proxy-list.download SOCKS5",
                "url": "https://www.proxy-list.download/api/v1/get?type=socks5",
                "parser": "line_by_line"
            }
        ]
        
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        }
        self.paid_proxy_base_url = "https://share.proxy.qg.net/get"
        
    def fetch_from_source(self, source):
        """从单个源获取代理"""
        print(f"🔄 正在获取: {source['name']}")
        
        try:
            response = requests.get(
                source["url"],
                headers=self.headers,
                timeout=15
            )
            
            if response.status_code == 200:
                proxies = self._parse_proxy_list(response.text, source["parser"])
                print(f"   ✅ 获取到 {len(proxies)} 个代理")
                return proxies
            else:
                print(f"   ❌ 请求失败: {response.status_code}")
                return []
                
        except Exception as e:
            print(f"   ❌ 获取失败: {str(e)}")
            return []
            
    def _parse_proxy_list(self, text, parser_type):
        """解析代理列表"""
        proxies = []
        
        if parser_type == "line_by_line":
            lines = text.strip().split('\n')
            for line in lines:
                line = line.strip()
                if self._is_valid_proxy_format(line):
                    proxies.append(line)
                    
        return list(set(proxies))  # 去重
        
    def _is_valid_proxy_format(self, proxy_string):
        """验证代理格式是否正确"""
        if not proxy_string or proxy_string.startswith('#'):
            return False
            
        if ':' not in proxy_string:
            return False
            
        try:
            ip, port = proxy_string.rsplit(':', 1)
            
            # 验证IP格式
            ip_parts = ip.split('.')
            if len(ip_parts) != 4:
                return False
                
            for part in ip_parts:
                if not part.isdigit() or not (0 <= int(part) <= 255):
                    return False
                    
            # 验证端口
            if not port.isdigit() or not (1 <= int(port) <= 65535):
                return False
                
            return True
            
        except:
            return False
            
    def _test_single_proxy(self, proxy, test_url, timeout=10):
        """测试单个代理是否能连通目标站"""
        try:
            proxy_dict = {
                "http": f"http://{proxy}",
                "https": f"http://{proxy}"
            }
            start_time = time.time()
            response = requests.get(
                test_url,
                proxies=proxy_dict,
                timeout=timeout,
                headers=self.headers
            )
            response_time = round(time.time() - start_time, 2)

            if response.status_code == 200 and len(response.text) > 500:
                return {
                    "proxy": proxy,
                    "speed": response_time,
                    "test_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
        except Exception:
            pass
        return None

    def fetch_paid_proxies(self, api_key, num=10, area="", isp=0, fmt="json"):
        """从付费接口获取代理，兼容 json/text 两种返回"""
        params = {
            "key": api_key,
            "num": num,
            "area": area,
            "isp": isp,
            "format": fmt,
            "seq": r"\r\n",
            "distinct": "false"
        }
        url = f"{self.paid_proxy_base_url}?{urlencode(params)}"
        print(f"💎 正在请求付费代理接口: num={num}, format={fmt}")

        try:
            response = requests.get(url, headers=self.headers, timeout=20)
            response.raise_for_status()
        except Exception as e:
            print(f"   ❌ 付费接口请求失败: {e}")
            return []

        # 优先按 JSON 解析
        try:
            payload = response.json()
            if isinstance(payload, dict) and payload.get("code") == "SUCCESS":
                servers = []
                for item in payload.get("data", []):
                    if isinstance(item, dict):
                        server = item.get("server")
                        if server and self._is_valid_proxy_format(server):
                            servers.append(server)
                if servers:
                    servers = list(set(servers))
                    print(f"   ✅ 付费接口返回 {len(servers)} 个代理(JSON)")
                    return servers
        except ValueError:
            pass

        # JSON 解析失败时按纯文本处理
        text_proxies = self._parse_proxy_list(response.text, "line_by_line")
        if text_proxies:
            print(f"   ✅ 付费接口返回 {len(text_proxies)} 个代理(TEXT)")
            return text_proxies

        print("   ❌ 付费接口未返回可解析代理")
        return []

    def get_working_paid_proxies(self, api_key, wanted=10, fetch_num=20, max_rounds=8, workers=30,
                                 test_url="https://free.supxh.xin/register"):
        """循环拉取付费代理并测试，直到收集到 wanted 个可用代理"""
        working_map = {}

        for round_idx in range(1, max_rounds + 1):
            if len(working_map) >= wanted:
                break

            print(f"\n🔁 第 {round_idx}/{max_rounds} 轮获取与测试付费代理")
            paid_proxies = self.fetch_paid_proxies(api_key=api_key, num=fetch_num, fmt="json")
            if not paid_proxies:
                # 有些接口参数组合会返回文本，这里做一次兜底
                paid_proxies = self.fetch_paid_proxies(api_key=api_key, num=fetch_num, fmt="txt")
            if not paid_proxies:
                continue

            tested = self.test_proxy_batch(
                proxies=paid_proxies,
                max_test=len(paid_proxies),
                workers=workers,
                test_url=test_url
            )

            for item in tested:
                proxy = item["proxy"]
                # 保留更快结果
                if proxy not in working_map or item["speed"] < working_map[proxy]["speed"]:
                    working_map[proxy] = item

            print(f"   📌 当前累计可用代理: {len(working_map)}/{wanted}")

        result = list(working_map.values())
        result.sort(key=lambda x: x["speed"])
        return result[:wanted]

    def test_proxy_batch(self, proxies, max_test=500, workers=50,
                         test_url="https://free.supxh.xin/register"):
        """多线程批量测试代理（直测目标站）"""
        test_list = random.sample(proxies, min(len(proxies), max_test))
        total = len(test_list)
        print(f"\n🧪 开始多线程测试代理 (共 {total} 个, {workers} 线程, 目标: {test_url})")

        working_proxies = []
        lock = threading.Lock()
        done_count = [0]

        def _task(proxy):
            result = self._test_single_proxy(proxy, test_url)
            with lock:
                done_count[0] += 1
                idx = done_count[0]
                if result:
                    working_proxies.append(result)
                    print(f"   ✅ [{idx}/{total}] {proxy} - {result['speed']}s  (已找到 {len(working_proxies)} 个)")
                elif idx % 50 == 0 or idx == total:
                    print(f"   ⏳ 进度 {idx}/{total}, 已找到 {len(working_proxies)} 个可用")
            return result

        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = {executor.submit(_task, p): p for p in test_list}
            for future in as_completed(futures):
                future.result()

        return working_proxies
        
    def get_fresh_proxies(self, test_count=500, workers=50):
        """获取新鲜的代理列表（多线程抓取 + 多线程测试）"""
        print("🚀 开始获取免费代理...")
        print("=" * 50)

        all_proxies = []
        lock = threading.Lock()

        def _fetch(source):
            proxies = self.fetch_from_source(source)
            with lock:
                all_proxies.extend(proxies)

        with ThreadPoolExecutor(max_workers=10) as executor:
            executor.map(_fetch, self.proxy_sources)

        unique_proxies = list(set(all_proxies))
        print(f"\n📊 总共获取到 {len(unique_proxies)} 个唯一代理")

        if not unique_proxies:
            print("❌ 没有获取到任何代理")
            return []

        working_proxies = self.test_proxy_batch(unique_proxies, max_test=test_count, workers=workers)

        working_proxies.sort(key=lambda x: x["speed"])

        print(f"\n🎯 找到 {len(working_proxies)} 个可用代理")

        return working_proxies
        
    def save_proxies(self, proxies, filename="working_proxies.json"):
        """保存代理到文件"""
        data = {
            "update_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "count": len(proxies),
            "proxies": proxies
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            
        print(f"💾 代理列表已保存到 {filename}")
        
    def load_proxies(self, filename="working_proxies.json"):
        """从文件加载代理"""
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            print(f"📁 从 {filename} 加载了 {data['count']} 个代理")
            print(f"   更新时间: {data['update_time']}")
            
            return data["proxies"]
            
        except FileNotFoundError:
            print(f"❌ 文件 {filename} 不存在")
            return []
        except Exception as e:
            print(f"❌ 加载文件失败: {str(e)}")
            return []

def main():
    """主程序"""
    import argparse
    parser = argparse.ArgumentParser(description="免费代理获取器 - 多线程版")
    parser.add_argument("-n", "--count", type=int, default=500, help="最多测试代理数量 (默认 500)")
    parser.add_argument("-w", "--workers", type=int, default=50, help="并发线程数 (默认 50)")
    parser.add_argument("--paid-key", type=str, default="", help="付费代理 key，填写后走付费接口")
    parser.add_argument("--wanted", type=int, default=10, help="需要的可用代理数量 (付费模式下生效)")
    parser.add_argument("--fetch-num", type=int, default=20, help="每轮从付费接口拉取数量 (付费模式下生效)")
    parser.add_argument("--max-rounds", type=int, default=8, help="付费接口最大轮数 (付费模式下生效)")
    args = parser.parse_args()

    print("🌐 免费代理获取器 v2.0 (多线程)")
    print(f"   测试数量: {args.count}, 并发线程: {args.workers}")
    print("=" * 50)

    fetcher = ProxyFetcher()
    if args.paid_key:
        print(f"💎 付费代理模式: 目标可用数={args.wanted}, 每轮拉取={args.fetch_num}, 最大轮数={args.max_rounds}")
        working_proxies = fetcher.get_working_paid_proxies(
            api_key=args.paid_key,
            wanted=args.wanted,
            fetch_num=args.fetch_num,
            max_rounds=args.max_rounds,
            workers=args.workers
        )
    else:
        working_proxies = fetcher.get_fresh_proxies(test_count=args.count, workers=args.workers)

    if working_proxies:
        fetcher.save_proxies(working_proxies)

        print(f"\n🏆 最快的 {min(20, len(working_proxies))} 个代理:")
        for i, proxy_info in enumerate(working_proxies[:20], 1):
            print(f"   {i:2d}. {proxy_info['proxy']} - {proxy_info['speed']}s")
    else:
        print("\n😞 没有找到可用的代理")
        print("\n💡 建议:")
        print("1. 检查网络连接")
        print("2. 稍后重试")
        print("3. 使用付费代理服务")

if __name__ == "__main__":
    main()