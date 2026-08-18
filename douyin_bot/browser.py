"""浏览器管理与登录态保持。

使用 Playwright 持久化上下文:第一次运行时会弹出浏览器窗口,
你在窗口里扫码登录一次,之后登录状态会保存在 profiles/ 目录里,
下次运行无需再登录。
"""

import random
from pathlib import Path

from playwright.sync_api import sync_playwright

# 模拟常见 Chrome 环境,降低被识别为自动化的概率
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


class BrowserManager:
    def __init__(
        self,
        profile_dir: Path,
        headless: bool = False,
        proxy_server: str = "",
        channel: str = "",
    ):
        self.profile_dir = Path(profile_dir)
        self.headless = headless
        self.proxy_server = proxy_server  # 例如 "http://127.0.0.1:9674";空=直连
        self.channel = channel  # "chrome"/"msedge"/"" (空=Playwright 自带内核)
        self._pw = None
        self.context = None
        self.page = None

    def start(self):
        self._pw = sync_playwright().start()
        launch_kwargs = dict(
            user_data_dir=str(self.profile_dir),
            headless=self.headless,
            viewport={"width": 1440, "height": 900},
            locale="zh-CN",
            timezone_id="Asia/Shanghai",
            args=[
                "--disable-blink-features=AutomationControlled",
                "--disable-dev-shm-usage",
                "--no-first-run",
            ],
        )
        if self.channel:
            # 使用真实浏览器(Chrome/Edge):用自己的 UA,更难被抖音识别为自动化
            launch_kwargs["channel"] = self.channel
        else:
            # Playwright 自带内核:模拟常见 Chrome 环境
            launch_kwargs["user_agent"] = USER_AGENT
        if self.proxy_server:
            # 显式指定代理(例如梯子)
            launch_kwargs["proxy"] = {"server": self.proxy_server}
        else:
            # 强制直连:避免走系统代理导致抖音判定海外 IP 弹验证码
            launch_kwargs["args"].append("--no-proxy-server")
        self.context = self._pw.chromium.launch_persistent_context(**launch_kwargs)
        # 抹掉 webdriver 自动化标记
        self.context.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined});"
        )
        self.page = self.context.pages[0] if self.context.pages else self.context.new_page()
        self.page.set_default_timeout(15000)
        return self.page

    def stop(self):
        try:
            if self.context:
                self.context.close()
        finally:
            if self._pw:
                self._pw.stop()


def human_delay(seconds_range, log=None, reason=""):
    """在 [min, max] 之间随机等待,模拟真人节奏。"""
    low, high = seconds_range
    wait = random.uniform(low, high)
    if log:
        log(f"⏳ {reason}等待 {wait:.1f} 秒...")
    import time

    time.sleep(wait)
