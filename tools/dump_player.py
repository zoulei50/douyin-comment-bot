"""保存播放器完整 HTML,分析弹幕输入框是否存在。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from douyin_bot.browser import BrowserManager

BASE = Path(__file__).resolve().parent.parent
PROFILE_DIR = BASE / "profiles"


def main():
    vid = sys.argv[1] if len(sys.argv) > 1 else "7674173375099724282"
    browser = BrowserManager(PROFILE_DIR, headless=False, channel="chrome")
    page = browser.start()
    try:
        page.goto(f"https://www.douyin.com/video/{vid}", wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(8000)
        html = page.locator("[data-e2e='player-container']").first.evaluate("e => e.outerHTML")
        out = BASE / "tools" / "player.html"
        out.write_text(html, encoding="utf-8")
        print(f"player HTML 已保存,长度: {len(html)}")

        # 关键词检查
        for kw in ["弹幕", "danmu", "Danmaku", "input", "清屏", "开关", "发送弹幕", "placeholder"]:
            print(f"  '{kw}' 出现次数: {html.count(kw)}")
    finally:
        browser.stop()


if __name__ == "__main__":
    main()
