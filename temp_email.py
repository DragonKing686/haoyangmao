"""临时邮箱模块 - 使用 linshiyou.com 生成临时邮箱并获取验证码"""

from __future__ import annotations

import re
import time
import string
import random
from typing import Optional, List

import requests
from bs4 import BeautifulSoup
from loguru import logger

import config


def _random_username(length: int = 10) -> str:
    chars = string.ascii_lowercase + string.digits
    return "".join(random.choices(chars, k=length))


class TempEmail:
    """linshiyou.com 临时邮箱客户端

    API 流程（从前端 JS 逆向）：
      1. GET /api/user?user=xxx@linshiyou.com  -> 初始化/创建邮箱
      2. GET /api/mail                          -> 获取全部邮件（HTML 格式）
      3. GET /api/mail?unseen=1                 -> 获取未读邮件（"DIE" = 无新邮件）
    邮件之间用 <-----TMAILNEXTMAIL-----> 分隔
    每封邮件用 <-----TMAILCHOPPER-----> 分隔为列表项 HTML 和正文 HTML
    """

    MAIL_SEPARATOR = "<-----TMAILNEXTMAIL----->"
    PART_SEPARATOR = "<-----TMAILCHOPPER----->"

    def __init__(self, username: Optional[str] = None):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Referer": f"https://{config.TEMP_EMAIL_DOMAIN}/",
        })

        self.username = username or _random_username()
        self.address = f"{self.username}@{config.TEMP_EMAIL_DOMAIN}"
        self._init_session()

    def _init_session(self):
        """访问首页获取 cookie，然后通过 /api/user 注册邮箱"""
        try:
            self.session.get(
                f"https://{config.TEMP_EMAIL_DOMAIN}/",
                timeout=config.REQUEST_TIMEOUT,
            )

            resp = self.session.get(
                f"https://{config.TEMP_EMAIL_DOMAIN}/api/user",
                params={"user": self.address},
                timeout=config.REQUEST_TIMEOUT,
            )
            returned_address = resp.text.strip()
            if returned_address:
                self.address = returned_address
                self.username = returned_address.split("@")[0]
            logger.info(f"临时邮箱初始化成功: {self.address}")
        except Exception as e:
            logger.error(f"初始化临时邮箱失败: {e}")
            raise

    def _parse_mails(self, raw_html: str) -> List[dict]:
        """解析 linshiyou.com 返回的邮件 HTML"""
        if not raw_html or raw_html.strip() == "DIE" or not raw_html.strip():
            return []

        mails = []
        parts = raw_html.split(self.MAIL_SEPARATOR)
        for part in parts:
            part = part.strip()
            if not part:
                continue
            segments = part.split(self.PART_SEPARATOR)
            list_html = segments[0] if len(segments) > 0 else ""
            body_html = segments[1] if len(segments) > 1 else ""

            subject = ""
            sender = ""
            mail_id = ""

            if list_html:
                soup = BeautifulSoup(list_html, "html.parser")
                subj_el = soup.select_one(".tmail-list-subject, .subject, h6, strong")
                if subj_el:
                    subject = subj_el.get_text(strip=True)
                from_el = soup.select_one(".tmail-list-from, .from, small")
                if from_el:
                    sender = from_el.get_text(strip=True)
                onclick = ""
                for el in soup.find_all(True, onclick=True):
                    onclick = el.get("onclick", "")
                    break
                id_match = re.search(r"showTMailBody\(['\"]?(\w+)['\"]?\)", onclick)
                if id_match:
                    mail_id = id_match.group(1)

            mails.append({
                "id": mail_id,
                "subject": subject,
                "from": sender,
                "body_html": body_html,
                "body_text": BeautifulSoup(body_html, "html.parser").get_text() if body_html else "",
            })
        return mails

    def check_inbox(self, unseen_only: bool = False) -> List[dict]:
        """检查收件箱"""
        try:
            params = {"unseen": "1"} if unseen_only else {}
            resp = self.session.get(
                f"https://{config.TEMP_EMAIL_DOMAIN}/api/mail",
                params=params,
                timeout=config.REQUEST_TIMEOUT,
            )
            raw = resp.text
            if raw.strip() == "DIE":
                return []
            return self._parse_mails(raw)
        except Exception as e:
            logger.warning(f"检查收件箱失败: {e}")
            return []

    def wait_for_verification_code(self) -> Optional[str]:
        """轮询等待验证码邮件并提取验证码"""
        logger.info(f"等待验证码邮件... (最长 {config.POLL_MAX_WAIT}s)")
        start = time.time()

        while time.time() - start < config.POLL_MAX_WAIT:
            mails = self.check_inbox(unseen_only=True)
            if not mails:
                mails = self.check_inbox(unseen_only=False)

            for mail in mails:
                code = self._extract_code(mail)
                if code:
                    logger.success(f"获取验证码成功: {code}")
                    return code

            elapsed = int(time.time() - start)
            logger.debug(f"暂无验证码邮件，已等待 {elapsed}s ...")
            time.sleep(config.POLL_INTERVAL)

        logger.error("等待验证码超时")
        return None

    @staticmethod
    def _extract_code(mail: dict) -> Optional[str]:
        """从邮件数据中提取验证码（支持数字和十六进制混合码）"""
        CODE_PATTERNS = [
            re.compile(r"验证码\s*[为是：:]\s*(\w{4,8})", re.IGNORECASE),
            re.compile(r"(?:verification|code|verify)[^a-zA-Z]{0,10}(\w{4,8})", re.IGNORECASE),
            re.compile(r"<strong>\s*(\w{4,8})\s*</strong>", re.IGNORECASE),
        ]
        FALLBACK_PATTERN = re.compile(r"\b([a-f0-9]{6})\b", re.IGNORECASE)

        for field in ("body_text", "body_html", "subject"):
            text = mail.get(field, "")
            if not text:
                continue
            text = str(text)
            for pattern in CODE_PATTERNS:
                match = pattern.search(text)
                if match:
                    return match.group(1).strip()
            match = FALLBACK_PATTERN.search(text)
            if match:
                return match.group(1)
        return None
