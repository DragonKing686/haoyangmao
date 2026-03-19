"""主程序 - 批量注册流程"""

from __future__ import annotations

import json
import time
import argparse
from pathlib import Path
from typing import Optional

from loguru import logger

import config
from temp_email import TempEmail
from register import Registrar


ACCOUNTS_FILE = Path("accounts.json")


def save_account(account: dict):
    """将注册成功的账号追加保存到 JSON 文件"""
    accounts = []
    if ACCOUNTS_FILE.exists():
        try:
            accounts = json.loads(ACCOUNTS_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, Exception):
            accounts = []

    accounts.append(account)
    ACCOUNTS_FILE.write_text(
        json.dumps(accounts, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    logger.info(f"账号已保存到 {ACCOUNTS_FILE} (共 {len(accounts)} 个)")


def register_single() -> Optional[dict]:
    """单个账号的完整注册流程"""
    registrar = Registrar()

    # 1. 创建临时邮箱
    temp_mail = TempEmail()
    email_username = temp_mail.username
    email = temp_mail.address

    # 2. 准备注册信息
    info = registrar.register_account(email_username)
    if not info:
        return None

    logger.info(f"准备注册 -> 用户: {info['username']}, 邮箱: {email}")

    # 3. 发送验证码
    if not registrar.send_verification_email(email):
        logger.error("发送验证码失败，跳过该账号")
        return None

    # 4. 等待并获取验证码
    code = temp_mail.wait_for_verification_code()
    if not code:
        logger.error("获取验证码失败，跳过该账号")
        return None

    # 5. 完成注册
    result = registrar.register(
        username=info["username"],
        password=info["password"],
        email=email,
        verification_code=code,
    )

    if result:
        account = {
            "username": result["username"],
            "password": result["password"],
            "email": result["email"],
            "registered_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        save_account(account)
        return account

    return None


def batch_register(count: int):
    """批量注册"""
    logger.info(f"开始批量注册，目标数量: {count}")
    success = 0
    fail = 0

    for i in range(1, count + 1):
        logger.info(f"\n{'='*50}")
        logger.info(f"正在注册第 {i}/{count} 个账号...")
        logger.info(f"{'='*50}")

        try:
            result = register_single()
            if result:
                success += 1
                logger.success(
                    f"第 {i} 个账号注册成功: {result['username']} / {result['email']}"
                )
            else:
                fail += 1
                logger.error(f"第 {i} 个账号注册失败")
        except Exception as e:
            fail += 1
            logger.error(f"第 {i} 个账号注册异常: {e}")

        if i < count:
            delay = config.BATCH_INTERVAL
            logger.info(f"等待 {delay}s 后注册下一个...")
            time.sleep(delay)

    logger.info(f"\n{'='*50}")
    logger.info(f"批量注册完成: 成功 {success}, 失败 {fail}, 共 {count}")
    logger.info(f"{'='*50}")


def main():
    parser = argparse.ArgumentParser(description="批量注册工具 (学习爬虫用)")
    parser.add_argument(
        "-n", "--count",
        type=int,
        default=config.BATCH_COUNT,
        help=f"注册数量 (默认 {config.BATCH_COUNT})",
    )
    parser.add_argument(
        "--single",
        action="store_true",
        help="只注册单个账号",
    )
    parser.add_argument(
        "--password",
        type=str,
        default=None,
        help=f"自定义密码 (默认 {config.DEFAULT_PASSWORD})",
    )
    args = parser.parse_args()

    if args.password:
        config.DEFAULT_PASSWORD = args.password

    logger.add(
        "register_{time:YYYY-MM-DD}.log",
        rotation="1 day",
        retention="7 days",
        encoding="utf-8",
    )

    if args.single:
        register_single()
    else:
        batch_register(args.count)


if __name__ == "__main__":
    main()
