"""验证:JS 点击点赞按钮能否触发点赞,data-e2e-state 是否翻转。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from douyin_bot.browser import BrowserManager

BASE = Path(__file__).resolve().parent.parent
PROFILE_DIR = BASE / "profiles"
OUT = Path(__file__).resolve().parent / "like-js.txt"

lines = []


def out(msg=""):
    print(msg, flush=True)
    lines.append(str(msg))


def digg_state(page):
    try:
        return page.locator("div[data-e2e='video-player-digg']").first.get_attribute("data-e2e-state")
    except Exception:
        return None


def main():
    vid = sys.argv[1] if len(sys.argv) > 1 else "7675000401782951204"
    browser = BrowserManager(PROFILE_DIR, headless=False, channel="chrome")
    page = browser.start()
    try:
        page.goto(f"https://www.douyin.com/video/{vid}", wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(8000)
        out(f"初始状态: {digg_state(page)}")

        # JS 点击点赞
        r = page.evaluate(
            """() => {
                const el = document.querySelector("div[data-e2e='video-player-digg']");
                if (!el) return '未找到点赞按钮';
                el.click();
                return '已JS点击';
            }"""
        )
        out(f"JS点击: {r}")
        page.wait_for_timeout(2500)
        out(f"点击后状态: {digg_state(page)}")

        # 再 JS 点击一次(取消)
        page.evaluate("""() => {
            const el = document.querySelector("div[data-e2e='video-player-digg']");
            if (el) el.click();
        }""")
        page.wait_for_timeout(2500)
        out(f"取消后状态: {digg_state(page)}")
        out("\n✅ 完成")
    finally:
        browser.stop()
        OUT.write_text("\n".join(lines), encoding="utf-8")
        out(f"(结果已保存到 {OUT})")


if __name__ == "__main__":
    main()
