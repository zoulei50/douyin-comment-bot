"""深挖:div[class*='comment'] 到底是什么元素,以及发布按钮在哪。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from douyin_bot.browser import BrowserManager

BASE = Path(__file__).resolve().parent.parent
PROFILE_DIR = BASE / "profiles"
OUT = Path(__file__).resolve().parent / "diag2.txt"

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

        # 1. 找出所有可见的 div[class*='comment'] 并打印结构
        out("--- 可见的 div[class*='comment'] 元素 ---")
        locs = page.locator("div[class*='comment']")
        for i in range(locs.count()):
            try:
                if locs.nth(i).is_visible(timeout=300):
                    html = locs.nth(i).evaluate("e => e.outerHTML")[:500]
                    out(f"[{i}] 可见, outerHTML:\n{html}\n---")
            except Exception:
                pass

        # 2. 点击第一个可见的,等待,确认输入框
        clicked = None
        for i in range(locs.count()):
            try:
                if locs.nth(i).is_visible(timeout=300):
                    locs.nth(i).click()
                    clicked = i
                    out(f"点击了 [{i}]")
                    break
            except Exception:
                pass
        page.wait_for_timeout(3000)
        ed = page.locator("[contenteditable]")
        out(f"contenteditable 数: {ed.count()}")

        # 3. 输入文字
        if ed.count() > 0:
            editor = ed.first
            editor.click()
            for ch in "测试评论0123":
                editor.type(ch, delay=50)
            page.wait_for_timeout(1500)

            # 4. 找发布按钮:按钮文本/class 含 post/send/发布
            out("\n--- 输入后的按钮候选 ---")
            for sel in [
                "button",
                "div[class*='post']",
                "[data-e2e*='post']",
                "div[class*='send']",
                "[class*='publish']",
            ]:
                try:
                    els = page.locator(sel)
                    n = els.count()
                    hits = []
                    for i in range(min(n, 12)):
                        el = els.nth(i)
                        try:
                            if not el.is_visible(timeout=200):
                                continue
                            txt = (el.inner_text() or "").strip()[:20]
                            cls = (el.get_attribute("class") or "")[:40]
                            hits.append(f"<{el.evaluate('e=>e.tagName')}> text='{txt}' class='{cls}'")
                        except Exception:
                            pass
                    if hits:
                        out(f"{sel}: {len(hits)} 个可见")
                        for h in hits:
                            out(f"    {h}")
                except Exception as e:
                    out(f"{sel}: {e}")
        else:
            out("⚠️ 输入框未出现")

        # 5. 截图
        shot = Path(__file__).resolve().parent / "diag2-shot.png"
        page.screenshot(path=str(shot))
        out(f"截图: {shot}")

        out("\n✅ 完成")
    finally:
        browser.stop()
        OUT.write_text("\n".join(lines), encoding="utf-8")
        out(f"(结果已保存到 {OUT})")


if __name__ == "__main__":
    main()
