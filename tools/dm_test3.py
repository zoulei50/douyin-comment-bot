"""验证:点控制栏弹幕按钮是否能打开弹幕设置面板并发送弹幕。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from douyin_bot.browser import BrowserManager

BASE = Path(__file__).resolve().parent.parent
PROFILE_DIR = BASE / "profiles"
OUT = Path(__file__).resolve().parent / "dm-test3.txt"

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
        page.wait_for_timeout(8000)

        # 悬停显示控制栏
        player = page.locator("[data-e2e='player-container']").first
        player.hover()
        page.wait_for_timeout(1500)

        # 找弹幕按钮
        btn = None
        for sel in [
            "div[class$='danmu']",
            "div[class*=' danmu']",
            "[data-e2e='player-container'] div[class*='danmu']",
        ]:
            try:
                loc = page.locator(sel).first
                if loc.is_visible(timeout=1200):
                    btn = loc
                    out(f"找到弹幕按钮: {sel}")
                    break
            except Exception:
                continue
        if not btn:
            out("❌ 未找到弹幕按钮,尝试 JS 直接找")
            try:
                info = page.evaluate(
                    """() => {
                        const els = [...document.querySelectorAll('[data-e2e="player-container"] div')];
                        const hit = els.filter(e => (e.className || '').includes('danmu') && e.children.length > 0);
                        return hit.slice(0,3).map(e => e.className + ' | ' + e.outerHTML.slice(0,120));
                    }"""
                )
                out(f"  JS 搜索结果: {info}")
            except Exception as e:
                out(f"  JS 失败: {e}")

        # 点击弹幕按钮
        if btn:
            try:
                btn.click()
                out("已点击弹幕按钮")
            except Exception as e:
                out(f"点击失败: {e}")
            page.wait_for_timeout(2500)

        # 检查弹幕设置面板和输入框
        panel = page.locator("div.danmu-setting-box")
        out(f"danmu-setting-box 数量: {panel.count()}")
        if panel.count() > 0:
            vis = panel.first.is_visible(timeout=2000)
            out(f"面板可见: {vis}")
            inp = page.locator("div.danmu-setting-box input").first
            out(f"面板内输入框数量: {page.locator('div.danmu-setting-box input').count()}")
            if inp.count() > 0 or True:
                try:
                    iv = inp.is_visible(timeout=1500)
                    out(f"输入框可见: {iv}")
                    if iv:
                        inp.click()
                        for ch in "666":
                            inp.type(ch, delay=80)
                        page.wait_for_timeout(800)
                        out(f"输入内容: '{inp.evaluate('e => e.value')}'")
                        # 点发送
                        send = page.locator("div.danmu-setting-box :text('发送')").first
                        if send.is_visible(timeout=1500):
                            send.click()
                            out("已点击发送")
                        else:
                            out("发送按钮不可见,按回车")
                            page.keyboard.press("Enter")
                        page.wait_for_timeout(2500)
                        val = inp.evaluate("e => e.value")
                        out(f"发送后输入框: '{val}'")
                        if not val:
                            out("✅ 弹幕已发送!")
                except Exception as e:
                    out(f"输入/发送出错: {e}")

        shot = Path(__file__).resolve().parent / "dm3-shot.png"
        page.screenshot(path=str(shot))
        out(f"截图: {shot}")
    finally:
        browser.stop()
        OUT.write_text("\n".join(lines), encoding="utf-8")
        out(f"(结果已保存到 {OUT})")


if __name__ == "__main__":
    main()
