"""项目配置"""

# 注册目标网站
REGISTER_URL = "http://newapi.baosiapi.com"
AFF_CODE = "ZE4P"

# 临时邮箱配置
TEMP_EMAIL_DOMAIN = "linshiyou.com"
TEMP_EMAIL_API = f"https://{TEMP_EMAIL_DOMAIN}/api"

# 注册配置
DEFAULT_PASSWORD = "Abc123456!"
BATCH_COUNT = 5

# 请求配置
REQUEST_TIMEOUT = 30
RETRY_COUNT = 3
RETRY_DELAY = 10
POLL_INTERVAL = 3
POLL_MAX_WAIT = 120

# 批量注册间隔（秒），避免"发送过于频繁"
BATCH_INTERVAL = 15
