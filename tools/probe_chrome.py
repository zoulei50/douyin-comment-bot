"""用真实 Chrome 内核打开搜索页,截图+保存HTML,看验证码页实际内容。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from douyin_bot.browser import BrowserManager

BASE = Path(__file__).resolve().parent.parent
PROFILE_DIR = BASE / "profiles"
OUT_DIR = Path(__file__).resolve().parent

lines = []


def out(msg=""):
    print(msg, flush=True)
    lines.append(str(msg))


def main():
    # 不传 UA,让真实 Chrome 用自己的
    browser = BrowserManager(PROFILE_DIR, headless=False, channel="chrome")
    page = browser.start()
    try:
        out("打开搜索页(真实 Chrome)...")
        page.goto(
            "https://www.douyin.com/search/%E7%BE%8E%E9%A3%9F?type=video",
            wait_until="domcontentloaded",
            timeout=30000,
        )
        page.wait_for_timeout(8000)
        out(f"标题: {page.title()}")
        out(f"URL: {page.url}")
        ua = page.evaluate("navigator.userAgent")
        out(f"实际 UA: {ua[:90]}")
        wd = page.evaluate("navigator.webdriver")
        out(f"navigator.webdriver = {wd}")

        # 截图
        shot = OUT_DIR / "captcha-shot.png"
        page.screenshot(path=str(shot), full_page=False)
        out(f"截图已保存: {shot}")

        # 保存 HTML
        html = OUT_DIR / "captcha-page.html"
        html.write_text(page.content(), encoding="utf-8")
        out(f"HTML 已保存: {html}({html.stat().st_size} 字节)")

        # body 文本
        try:
            text = page.locator("body").inner_text(timeout=4000)
            out(f"body 文本({len(text)}字): {text.strip()[:400]}")
        except Exception as e:
            out(f"body 文本读取失败: {e}")

        # 再等 10 秒观察
        out("等待 10 秒观察变化...")
        for i in range(4):
            page.wait_for_timeout(2500)
            try:
                n = page.locator('a[href*="/video/"]').count()
            except Exception:
                n = -1
            out(f"  +{(i + 1) * 2.5:.0f}s 标题='{page.title()}' 链接数={n}")

        out("✅ 完成")
    finally:
        browser.stop()


if __name__ == "__main__":
    main()
