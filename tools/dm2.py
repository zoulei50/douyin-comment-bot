"""深挖播放器:找弹幕开关/输入框的真实位置。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from douyin_bot.browser import BrowserManager

BASE = Path(__file__).resolve().parent.parent
PROFILE_DIR = BASE / "profiles"
OUT = Path(__file__).resolve().parent / "dm2.txt"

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

        # 1. 播放器内部所有 data-e2e
        out("--- 播放器内 data-e2e 元素 ---")
        try:
            els = page.locator("[data-e2e='player-container'] [data-e2e]")
            seen = set()
            for i in range(els.count()):
                e2e = els.nth(i).get_attribute("data-e2e") or ""
                if e2e in seen:
                    continue
                seen.add(e2e)
                vis = els.nth(i).is_visible(timeout=300)
                tag = els.nth(i).evaluate("e => e.tagName")
                out(f"  [{'✓' if vis else '✗'}] <{tag}> {e2e}")
        except Exception as e:
            out(f"  {e}")

        # 2. 含"弹幕"文字的元素
        out("\n--- 含'弹幕'文字的元素 ---")
        try:
            els = page.locator("text=弹幕")
            out(f"  数量: {els.count()}")
            for i in range(min(els.count(), 10)):
                try:
                    el = els.nth(i)
                    tag = el.evaluate("e => e.tagName")
                    vis = el.is_visible(timeout=300)
                    cls = (el.get_attribute("class") or "")[:60]
                    txt = (el.inner_text() or "").strip()[:30]
                    out(f"  [{i}] <{tag}> 可见={vis} text='{txt}' class='{cls}'")
                except Exception:
                    pass
        except Exception as e:
            out(f"  {e}")

        # 3. 悬停播放器后,再看控制栏底部
        try:
            page.locator("[data-e2e='player-container']").first.hover()
            page.wait_for_timeout(1200)
        except Exception:
            pass
        out("\n--- 悬停后:播放器内所有 input/contenteditable ---")
        for sel in ["input", "[contenteditable]", "textarea"]:
            try:
                els = page.locator(f"[data-e2e='player-container'] {sel}")
                n = els.count()
                out(f"  {sel}: {n} 个")
                for i in range(min(n, 5)):
                    el = els.nth(i)
                    ph = el.get_attribute("placeholder") or ""
                    vis = el.is_visible(timeout=300)
                    cls = (el.get_attribute("class") or "")[:60]
                    out(f"    [{i}] 可见={vis} ph='{ph}' class='{cls}'")
            except Exception as e:
                out(f"  {sel}: {e}")

        # 4. 整个播放器 HTML(截取关键部分:控制栏)
        out("\n--- player-container 的 HTML 大小 ---")
        try:
            html = page.locator("[data-e2e='player-container']").first.evaluate("e => e.outerHTML")
            out(f"  HTML 长度: {len(html)}")
            # 找 danmaku 相关片段
            import re

            for m in re.finditer(r".{60}danmaku.{60}", html, re.I):
                out(f"  ...{m.group(0)}...")
        except Exception as e:
            out(f"  {e}")

        # 5. 全局搜索:页面上所有 placeholder 含 弹幕/友善 的输入
        out("\n--- 全页面输入类元素(最终确认) ---")
        for sel in ["input", "[contenteditable]", "textarea"]:
            try:
                els = page.locator(sel)
                n = els.count()
                out(f"  {sel}: {n} 个")
                for i in range(min(n, 8)):
                    el = els.nth(i)
                    ph = el.get_attribute("placeholder") or ""
                    vis = el.is_visible(timeout=300)
                    cls = (el.get_attribute("class") or "")[:50]
                    out(f"    [{i}] 可见={vis} ph='{ph}' class='{cls}'")
            except Exception:
                pass

        out("\n✅ 完成")
    finally:
        browser.stop()
        OUT.write_text("\n".join(lines), encoding="utf-8")
        out(f"(结果已保存到 {OUT})")


if __name__ == "__main__":
    main()
