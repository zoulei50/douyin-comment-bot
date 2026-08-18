"""验证 v2:用 JS 点击弹幕按钮打开面板并发送弹幕。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from douyin_bot.browser import BrowserManager

BASE = Path(__file__).resolve().parent.parent
PROFILE_DIR = BASE / "profiles"
OUT = Path(__file__).resolve().parent / "dm-test4.txt"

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
        # 等播放器稳定(最多 30 秒),期间页面可能发生 SPA 跳转
        for _ in range(15):
            page.wait_for_timeout(2000)
            try:
                if page.locator("[data-e2e='player-container']").count() > 0:
                    break
            except Exception:
                pass
        out(f"标题: {page.title()}")
        page.wait_for_timeout(3000)

        # JS 点击弹幕按钮(带重试,页面可能跳转导致上下文销毁)
        r = "未执行"
        for attempt in range(4):
            try:
                r = page.evaluate(
                    """() => {
                        const els = [...document.querySelectorAll('[data-e2e="player-container"] div')];
                        const btn = els.find(e => (e.className || '').includes(' danmu') || (e.className || '').trim().endsWith('danmu'));
                        if (!btn) return '未找到按钮';
                        btn.click();
                        return '已 JS 点击: ' + btn.className;
                    }"""
                )
                break
            except Exception as e:
                r = f"第{attempt + 1}次失败: {str(e)[:60]}"
                page.wait_for_timeout(3000)
        out(f"JS点击结果: {r}")
        page.wait_for_timeout(3000)

        # 检查面板
        panel = page.locator("div.danmu-setting-box")
        out(f"danmu-setting-box 数量: {panel.count()}")
        if panel.count() > 0:
            vis = panel.first.is_visible(timeout=2000)
            out(f"面板可见: {vis}")
            panel.first.hover()
            page.wait_for_timeout(1000)

        inp = page.locator("div.danmu-setting-box input").first
        if inp.count() > 0:
            out(f"输入框存在,可见: {inp.is_visible(timeout=1500)}")
            try:
                inp.click(timeout=3000)
            except Exception as e:
                out(f"点击输入框失败({e}),JS聚焦")
                page.evaluate(
                    """() => {
                        const i = document.querySelector('div.danmu-setting-box input');
                        if (i) { i.focus(); i.click(); }
                    }"""
                )
            page.wait_for_timeout(500)
            for ch in "666":
                inp.type(ch, delay=80)
            page.wait_for_timeout(800)
            out(f"输入内容: '{inp.evaluate('e => e.value')}'")

            # 点发送(JS)
            r2 = page.evaluate(
                """() => {
                    const box = document.querySelector('div.danmu-setting-box');
                    if (!box) return '无面板';
                    const els = [...box.querySelectorAll('div,span,button')];
                    const b = els.find(e => e.textContent.trim() === '发送');
                    if (b) { b.click(); return '已点发送'; }
                    return '未找到发送';
                }"""
            )
            out(f"发送: {r2}")
            page.wait_for_timeout(2500)
            try:
                val = inp.evaluate("e => e.value")
                out(f"发送后输入框: '{val}'")
                if not val:
                    out("✅ 弹幕已发送!")
            except Exception:
                out("输入框已消失(可能已发送)")

        shot = Path(__file__).resolve().parent / "dm4-shot.png"
        page.screenshot(path=str(shot))
        out(f"截图: {shot}")
    finally:
        browser.stop()
        OUT.write_text("\n".join(lines), encoding="utf-8")
        out(f"(结果已保存到 {OUT})")


if __name__ == "__main__":
    main()
