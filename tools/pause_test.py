"""实验:暂停视频前后,弹幕面板/输入框是否被卸载。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from douyin_bot.browser import BrowserManager

BASE = Path(__file__).resolve().parent.parent
PROFILE_DIR = BASE / "profiles"
OUT = Path(__file__).resolve().parent / "pause-test.txt"

lines = []


def out(msg=""):
    print(msg, flush=True)
    lines.append(str(msg))


def state(page):
    try:
        return {
            "panel": page.locator("div.danmu-setting-box").count(),
            "input": page.locator("div.danmu-setting-box input[type='text']").count(),
            "ph_input": page.locator("input[placeholder*='弹幕']").count(),
        }
    except Exception as e:
        return {"err": str(e)[:40]}


def main():
    vid = sys.argv[1] if len(sys.argv) > 1 else "7674173375099724282"
    browser = BrowserManager(PROFILE_DIR, headless=False, channel="chrome")
    page = browser.start()
    try:
        page.goto(f"https://www.douyin.com/video/{vid}", wait_until="domcontentloaded", timeout=30000)
        # 等面板挂载
        for i in range(30):
            page.wait_for_timeout(3000)
            if page.locator("div.danmu-setting-box").count() > 0:
                out(f"面板第 {i + 1} 轮挂载")
                break
        out(f"挂载后: {state(page)}")

        # 不暂停,直接连续观察 10 秒
        for i in range(5):
            page.wait_for_timeout(2000)
            out(f"播放中 +{(i + 1) * 2}s: {state(page)}")

        # 暂停视频,观察 10 秒
        try:
            page.evaluate("() => { const v = document.querySelector('video'); if (v) v.pause(); }")
            out("已暂停视频")
        except Exception as e:
            out(f"暂停失败: {e}")
        for i in range(5):
            page.wait_for_timeout(2000)
            out(f"暂停后 +{(i + 1) * 2}s: {state(page)}")

        # 恢复播放再观察
        try:
            page.evaluate("() => { const v = document.querySelector('video'); if (v) v.play(); }")
            out("已恢复播放")
        except Exception as e:
            out(f"恢复失败: {e}")
        for i in range(3):
            page.wait_for_timeout(2000)
            out(f"恢复后 +{(i + 1) * 2}s: {state(page)}")
    finally:
        browser.stop()
        OUT.write_text("\n".join(lines), encoding="utf-8")
        out(f"(结果已保存到 {OUT})")


if __name__ == "__main__":
    main()
