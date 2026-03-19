# 批量注册工具（爬虫学习项目）

学习 Python 爬虫 & 自动化的练手项目。

## 工作流程

1. 通过 `linshiyou.com` 生成临时邮箱地址
2. 向 `newapi.baosiapi.com` 请求发送邮箱验证码
3. 轮询临时邮箱 API 获取验证码邮件
4. 从邮件内容中提取验证码
5. 使用验证码完成注册
6. 将账号信息保存到 `accounts.json`

## 安装

```bash
pip install -r requirements.txt
```

## 使用

```bash
# 注册单个账号
python main.py --single

# 批量注册 (默认 5 个)
python main.py

# 指定数量
python main.py -n 10

# 自定义密码
python main.py --single --password "MyPassword123!"
```

## 项目结构

```
├── config.py        # 配置文件
├── temp_email.py    # 临时邮箱模块
├── register.py      # 注册模块
├── main.py          # 主程序入口
├── requirements.txt # 依赖
└── README.md        # 说明文档
```

## 配置

编辑 `config.py` 可调整：

- `BATCH_COUNT` - 默认批量注册数量
- `DEFAULT_PASSWORD` - 默认密码
- `POLL_INTERVAL` - 轮询间隔（秒）
- `POLL_MAX_WAIT` - 等待验证码最大时间（秒）
