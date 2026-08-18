"""诊断:输入弹幕文字后,发送按钮的状态与可点击性。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from douyin_bot.browser import BrowserManager

BASE = Path(__file__).resolve().parent.parent
PROFILE_DIR = BASE / "profiles"
OUT = Path(__file__).resolve().parent / "dm-send-diag.txt"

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

        # 等面板挂载(最多 90 秒),挂载后强制显示
        got = False
        for i in range(30):
            page.wait_for_timeout(3000)
            try:
                if page.locator("div.danmu-setting-box").count() > 0:
                    out(f"面板在第 {i + 1} 轮挂载")
                    got = True
                    break
            except Exception:
                pass
        if not got:
            out("❌ 面板始终未挂载(抖音端随机行为),本次无法复现")
            return

        page.evaluate(
            """() => {
                const box = document.querySelector('div.danmu-setting-box');
                box.style.cssText = 'display:block !important;visibility:visible !important;opacity:1 !important;position:fixed !important;left:200px;top:150px;z-index:99999;width:380px;';
                const inp = box.querySelector('input[type="text"]');
                if (inp) inp.style.cssText = 'display:block !important;visibility:visible !important;opacity:1 !important;width:280px;height:36px;';
            }"""
        )
        page.wait_for_timeout(1000)

        inp = page.locator("div.danmu-setting-box input[type='text']").first
        if not inp.is_visible(timeout=2000):
            out("❌ 输入框不可见")
            return
        out("输入框可见,开始输入 '666'...")
        try:
            inp.click(timeout=3000)
        except Exception:
            page.evaluate("document.querySelector('div.danmu-setting-box input[type=\"text\"]').focus()")
        page.wait_for_timeout(400)
        for ch in "666":
            inp.type(ch, delay=80)
        page.wait_for_timeout(1200)
        out(f"输入后内容: '{inp.evaluate('e => e.value')}'")

        # 打印面板内所有含"发送"文字的元素
        out("\n--- 面板内所有含'发送'的元素 ---")
        info = page.evaluate(
            """() => {
                const box = document.querySelector('div.danmu-setting-box');
                if (!box) return '无面板';
                const els = [...box.querySelectorAll('div,span,button,i')];
                const hits = els.filter(e => (e.textContent || '').includes('发送'));
                return hits.map(e => ({
                    tag: e.tagName,
                    text: (e.textContent || '').trim().slice(0, 20),
                    cls: (e.className || '').toString().slice(0, 50),
                    visible: e.offsetWidth > 0 && e.offsetHeight > 0 && getComputedStyle(e).visibility !== 'hidden',
                    display: getComputedStyle(e).display,
                    disabled: e.disabled === true,
                }));
            }"""
        )
        for h in info:
            out(f"  <{h['tag']}> text='{h['text']}' cls='{h['cls']}' 可见={h['visible']} display={h['display']} disabled={h['disabled']}")

        # 尝试用各种方式点击发送
        out("\n--- 尝试点击发送 ---")
        r1 = page.evaluate(
            """() => {
                const box = document.querySelector('div.danmu-setting-box');
                const els = [...box.querySelectorAll('div,span,button')];
                const b = els.find(e => (e.textContent || '').trim() === '发送' && e.offsetWidth > 0);
                if (b) { b.click(); return '点击成功(可见的): ' + b.tagName; }
                const b2 = els.find(e => (e.textContent || '').trim() === '发送');
                if (b2) { b2.click(); return '点击成功(隐藏的): ' + b2.tagName; }
                return '未找到';
            }"""
        )
        out(f"JS 点击结果: {r1}")
        page.wait_for_timeout(2500)
        try:
            val = inp.evaluate("e => e.value")
            out(f"点击后输入框: '{val}'")
        except Exception:
            out("输入框已消失")

        if r1 != "未找到":
            out("✅ 本次发送点击成功")
        else:
            out("❌ 未能点击发送按钮")
    finally:
        browser.stop()
        OUT.write_text("\n".join(lines), encoding="utf-8")
        out(f"(结果已保存到 {OUT})")


if __name__ == "__main__":
    main()
