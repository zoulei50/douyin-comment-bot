"""探因:采样面板挂载时间线,测试多种触发方式。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from douyin_bot.browser import BrowserManager

BASE = Path(__file__).resolve().parent.parent
PROFILE_DIR = BASE / "profiles"
OUT = Path(__file__).resolve().parent / "dm-timeline.txt"

lines = []


def out(msg=""):
    print(msg, flush=True)
    lines.append(str(msg))


def state(page):
    try:
        return {
            "panel": page.locator("div.danmu-setting-box").count(),
            "btn": page.locator("div[class$='danmu']").count(),
            "paused": page.evaluate(
                "() => { const v = document.querySelector('video'); return v ? v.paused : 'no-video'; }"
            ),
            "time": page.evaluate(
                "() => { const v = document.querySelector('video'); return v ? Math.round(v.currentTime) : 0; }"
            ),
        }
    except Exception as e:
        return {"err": str(e)[:50]}


def main():
    vid = sys.argv[1] if len(sys.argv) > 1 else "7674173375099724282"
    browser = BrowserManager(PROFILE_DIR, headless=False, channel="chrome")
    page = browser.start()
    try:
        page.goto(f"https://www.douyin.com/video/{vid}", wait_until="domcontentloaded", timeout=30000)
        for i in range(30):  # 60 秒
            page.wait_for_timeout(2000)
            s = state(page)
            out(f"+{(i + 1) * 2}s panel={s.get('panel')} btn={s.get('btn')} paused={s.get('paused')} t={s.get('time')}s")
            if s.get("panel", 0) > 0:
                break
            # 每隔几轮点一次弹幕按钮试试
            if i % 6 == 4:
                try:
                    r = page.evaluate(
                        """() => {
                            const els = [...document.querySelectorAll('[data-e2e="player-container"] div')];
                            const btn = els.find(e => (e.className || '').includes(' danmu') || (e.className || '').trim().endsWith('danmu'));
                            if (!btn) return;
                            btn.click();
                        }"""
                    )
                    out(f"    → 尝试点击弹幕按钮")
                except Exception:
                    pass
        # 最终状态
        s = state(page)
        out(f"最终: panel={s.get('panel')} btn={s.get('btn')}")
        if s.get("panel", 0) > 0:
            out("面板在 DOM 中,测试 JS 强制显示 + 输入 + 发送...")
            page.evaluate(
                """() => {
                    const box = document.querySelector('div.danmu-setting-box');
                    if (!box) return;
                    box.style.cssText = 'display:block !important;visibility:visible !important;opacity:1 !important;position:fixed !important;left:200px;top:150px;z-index:99999;width:380px;';
                    const inp = box.querySelector('input[type="text"]');
                    if (inp) inp.style.cssText = 'display:block !important;visibility:visible !important;opacity:1 !important;width:280px;height:36px;';
                    const send = [...box.querySelectorAll('div,span')].find(e => e.textContent.trim() === '发送');
                    if (send) send.style.cssText = 'display:block !important;visibility:visible !important;opacity:1 !important;';
                }"""
            )
            page.wait_for_timeout(1000)
            inp = page.locator("div.danmu-setting-box input[type='text']").first
            out(f"输入框可见: {inp.is_visible(timeout=1500)}")
            try:
                inp.click(timeout=3000)
            except Exception:
                page.evaluate("document.querySelector('div.danmu-setting-box input[type=\"text\"]').focus()")
            page.wait_for_timeout(400)
            for ch in "666":
                inp.type(ch, delay=80)
            page.wait_for_timeout(600)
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
                out(f"发送后: '{val}'")
                if not val:
                    out("✅ 弹幕已发送!")
            except Exception:
                out("输入框已消失(可能已发送)")
        else:
            out("❌ 面板始终未挂载")
    finally:
        browser.stop()
        OUT.write_text("\n".join(lines), encoding="utf-8")
        out(f"(结果已保存到 {OUT})")


if __name__ == "__main__":
    main()
