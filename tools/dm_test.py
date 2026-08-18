"""聚焦测试:等待弹幕输入框出现并真实发送一条弹幕。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from douyin_bot.browser import BrowserManager

BASE = Path(__file__).resolve().parent.parent
PROFILE_DIR = BASE / "profiles"
OUT = Path(__file__).resolve().parent / "dm-test.txt"

lines = []


def out(msg=""):
    print(msg, flush=True)
    lines.append(str(msg))


def main():
    vid = sys.argv[1] if len(sys.argv) > 1 else "7674173375099724282"
    browser = BrowserManager(PROFILE_DIR, headless=False, channel="chrome")
    page = browser.start()
    try:
        page.goto(f"https://www.douyin.com/video/{vid}", wait_until="domcontentloaded", timeout=30000)

        # 轮询等待弹幕输入框出现(最长 60 秒),期间反复悬停播放器
        inp = None
        for i in range(30):
            try:
                page.locator("[data-e2e='player-container']").first.hover()
            except Exception:
                pass
            try:
                loc = page.locator("input[placeholder*='弹幕']").first
                if loc.is_visible(timeout=800):
                    inp = loc
                    out(f"✅ 第 {i + 1} 轮找到弹幕输入框")
                    break
                if loc.count() > 0:  # 在 DOM 里但不可见
                    out(f"   第 {i + 1} 轮:输入框在 DOM 但不可见")
            except Exception:
                pass
            page.wait_for_timeout(2000)
        if not inp:
            out("❌ 60 秒内未找到弹幕输入框,该视频网页版可能不支持发弹幕")
            return

        # 输入
        inp.click()
        for ch in "666":
            inp.type(ch, delay=80)
        page.wait_for_timeout(800)
        try:
            out(f"输入框内容: '{inp.evaluate('e => e.value')}'")
        except Exception:
            pass

        # 发送:先找"发送"按钮,找不到回车
        sent_btn = None
        try:
            btn = page.locator("text=发送").last
            if btn.is_visible(timeout=1500):
                sent_btn = btn
                out("找到发送按钮")
        except Exception:
            pass
        if sent_btn:
            sent_btn.click()
        else:
            out("未找到发送按钮,按回车")
            page.keyboard.press("Enter")
        page.wait_for_timeout(2500)

        try:
            val = inp.evaluate("e => e.value")
            out(f"发送后输入框内容: '{val}'")
            if not val:
                out("✅ 输入框已清空 → 弹幕已发送!")
            else:
                out("⚠️ 输入框还有内容,可能没发出去")
        except Exception:
            out("输入框已不存在(可能已发送)")

        shot = Path(__file__).resolve().parent / "dm-shot.png"
        page.screenshot(path=str(shot))
        out(f"截图: {shot}")
    finally:
        browser.stop()
        OUT.write_text("\n".join(lines), encoding="utf-8")
        out(f"(结果已保存到 {OUT})")


if __name__ == "__main__":
    main()
