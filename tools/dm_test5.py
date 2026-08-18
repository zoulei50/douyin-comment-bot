"""验证 v3:不悬停播放器,等弹幕面板自动挂载后 JS 强制显示并发送。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from douyin_bot.browser import BrowserManager

BASE = Path(__file__).resolve().parent.parent
PROFILE_DIR = BASE / "profiles"
OUT = Path(__file__).resolve().parent / "dm-test5.txt"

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
        # 不悬停,等面板自动挂载
        panel_state = "未出现"
        for i in range(12):
            page.wait_for_timeout(3000)
            try:
                n = page.locator("div.danmu-setting-box").count()
                if n > 0:
                    panel_state = f"第{i + 1}轮出现"
                    break
            except Exception:
                pass
        out(f"面板状态: {panel_state}")
        out(f"面板数量: {page.locator('div.danmu-setting-box').count()}")

        inp = None
        if page.locator("div.danmu-setting-box").count() > 0:
            # JS 强制显示面板和输入框
            page.evaluate(
                """() => {
                    const box = document.querySelector('div.danmu-setting-box');
                    if (!box) return;
                    box.style.cssText = 'display:block !important;visibility:visible !important;opacity:1 !important;position:fixed !important;left:200px;top:150px;z-index:99999;width:380px;';
                    const inp = box.querySelector('input');
                    if (inp) inp.style.cssText = 'display:block !important;visibility:visible !important;opacity:1 !important;width:280px;height:36px;';
                    const send = [...box.querySelectorAll('div,span')].find(e => e.textContent.trim() === '发送');
                    if (send) send.style.cssText = 'display:block !important;visibility:visible !important;opacity:1 !important;';
                }"""
            )
            page.wait_for_timeout(1000)
            inp = page.locator("div.danmu-setting-box input").first
            out(f"输入框存在: {inp.count() > 0},可见: {inp.is_visible(timeout=1500) if inp.count() > 0 else False}")

        if inp and inp.count() > 0:
            try:
                inp.click(timeout=3000)
            except Exception:
                page.evaluate("document.querySelector('div.danmu-setting-box input').focus()")
            page.wait_for_timeout(500)
            for ch in "666":
                inp.type(ch, delay=80)
            page.wait_for_timeout(800)
            out(f"输入内容: '{inp.evaluate('e => e.value')}'")

            r = page.evaluate(
                """() => {
                    const box = document.querySelector('div.danmu-setting-box');
                    const els = [...box.querySelectorAll('div,span,button')];
                    const b = els.find(e => e.textContent.trim() === '发送');
                    if (b) { b.click(); return '已点发送'; }
                    return '未找到发送';
                }"""
            )
            out(f"发送: {r}")
            page.wait_for_timeout(2500)
            try:
                val = inp.evaluate("e => e.value")
                out(f"发送后输入框: '{val}'")
                if not val:
                    out("✅ 弹幕已发送!")
            except Exception:
                out("输入框已消失(可能已发送)")
        else:
            out("❌ 面板未挂载/输入框不可用")

        shot = Path(__file__).resolve().parent / "dm5-shot.png"
        page.screenshot(path=str(shot))
        out(f"截图: {shot}")
    finally:
        browser.stop()
        OUT.write_text("\n".join(lines), encoding="utf-8")
        out(f"(结果已保存到 {OUT})")


if __name__ == "__main__":
    main()
