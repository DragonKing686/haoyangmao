"""注册模块 - 在 newapi.baosiapi.com 完成账号注册"""

from __future__ import annotations

import time
import string
import random
from typing import Optional

import requests
from loguru import logger

import config


def _random_string(length: int = 8) -> str:
    chars = string.ascii_lowercase + string.digits
    return "".join(random.choices(chars, k=length))


class Registrar:
    """BaosiAPI (New API) 注册客户端"""

    def __init__(self):
        self.base_url = config.REGISTER_URL
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Referer": f"{self.base_url}/register?aff={config.AFF_CODE}",
            "Origin": self.base_url,
        })

    def send_verification_email(self, email: str) -> bool:
        """请求发送邮箱验证码"""
        url = f"{self.base_url}/api/verification"
        payload = {"email": email, "turnstile": ""}
        logger.info(f"请求发送验证码到: {email}")

        for attempt in range(1, config.RETRY_COUNT + 1):
            try:
                resp = self.session.get(
                    url,
                    params=payload,
                    timeout=config.REQUEST_TIMEOUT,
                )
                data = resp.json()
                if data.get("success"):
                    logger.success(f"验证码发送成功: {email}")
                    return True
                msg = data.get("message", "未知错误")
                logger.warning(f"发送验证码失败 (第{attempt}次): {msg}")
                if "频繁" in msg or "frequent" in msg.lower():
                    wait = config.RETRY_DELAY * attempt
                    logger.info(f"频率限制，等待 {wait}s 后重试...")
                    time.sleep(wait)
            except Exception as e:
                logger.warning(f"请求异常 (第{attempt}次): {e}")

        logger.error(f"验证码发送最终失败: {email}")
        return False

    def register(
        self,
        username: str,
        password: str,
        email: str,
        verification_code: str,
    ) -> Optional[dict]:
        """完成账号注册"""
        url = f"{self.base_url}/api/user/register"
        payload = {
            "username": username,
            "display_name": username,
            "password": password,
            "email": email,
            "verification_code": verification_code,
            "aff_code": config.AFF_CODE,
        }
        logger.info(f"提交注册: username={username}, email={email}")

        for attempt in range(1, config.RETRY_COUNT + 1):
            try:
                resp = self.session.post(
                    url,
                    json=payload,
                    timeout=config.REQUEST_TIMEOUT,
                )
                data = resp.json()
                if data.get("success"):
                    logger.success(f"注册成功: {username}")
                    return {
                        "username": username,
                        "password": password,
                        "email": email,
                        "response": data,
                    }
                logger.warning(f"注册失败 (第{attempt}次): {data.get('message', '未知错误')}")
            except Exception as e:
                logger.warning(f"注册请求异常 (第{attempt}次): {e}")

        logger.error(f"注册最终失败: {username}")
        return None

    def register_account(self, email_username: str) -> Optional[dict]:
        """
        单账号注册完整流程（不含邮箱验证码获取）:
        生成用户名 -> 发送验证码 -> 返回待验证信息
        """
        username = f"user_{_random_string(8)}"
        password = config.DEFAULT_PASSWORD
        email = f"{email_username}@{config.TEMP_EMAIL_DOMAIN}"
        return {
            "username": username,
            "password": password,
            "email": email,
            "email_username": email_username,
        }
