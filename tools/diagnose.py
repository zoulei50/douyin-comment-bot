"""诊断:为什么真实运行时找不到评论输入框。打开指定视频,逐项检查并截图。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from douyin_bot.browser import BrowserManager
from douyin_bot import selectors as S

BASE = Path(__file__).resolve().parent.parent
PROFILE_DIR = BASE / "profiles"
OUT = Path(__file__).resolve().parent / "diag.txt"

lines = []


def out(msg=""):
    print(msg, flush=True)
    lines.append(str(msg))


def main():
    vid = sys.argv[1] if len(sys.argv) > 1 else "7642351924520437093"
    browser = BrowserManager(PROFILE_DIR, headless=False, channel="chrome")
    page = browser.start()
    try:
        page.goto(f"https://www.douyin.com/video/{vid}", wait_until="domcontentloaded", timeout=30000)
        for i in range(6):
            page.wait_for_timeout(3000)
            out(f"=== +{(i+1)*3}s ===")
            out(f"标题: {page.title()}")
            out(f"video 数: {page.locator('video').count()}")
            out(f"feed-comment-icon 数: {page.locator('div[data-e2e=\"feed-comment-icon\"]').count()}")
            out(f"comment-list 数: {page.locator('div[data-e2e=\"comment-list\"]').count()}")
            out(f"contenteditable 数: {page.locator('[contenteditable]').count()}")
            if page.locator("video").count() > 0 and page.locator(
                'div[data-e2e="feed-comment-icon"]'
            ).count() > 0:
                break

        # 截图
        shot = Path(__file__).resolve().parent / "diag-shot.png"
        page.screenshot(path=str(shot), full_page=False)
        out(f"截图: {shot}")

        # 尝试点击各种候选,观察 contenteditable 是否出现
        for sel, name in [
            ("div[data-e2e='feed-comment-icon']", "feed-comment-icon"),
            ("div[class*='comment']", "div[class*='comment'](探测脚本之前点中的)"),
            ("[data-e2e='comment-list']", "comment-list"),
            ("div[data-e2e='feed-comment-icon'] svg", "icon内svg"),
        ]:
            try:
                loc = page.locator(sel).first
                if loc.is_visible(timeout=1500):
                    loc.click()
                    page.wait_for_timeout(2500)
                    n = page.locator("[contenteditable]").count()
                    out(f"点击 {name} -> contenteditable 数={n}")
                    if n > 0:
                        # 打印输入框信息
                        el = page.locator("[contenteditable]").first
                        try:
                            cls = el.get_attribute("class")
                            out(f"  输入框 class: {cls}")
                            out(f"  可见: {el.is_visible()}")
                        except Exception:
                            pass
                        break
                else:
                    out(f"{name}: 不可见")
            except Exception as e:
                out(f"{name}: 异常 {e}")

        # 打印所有 data-e2e(带可见性标记)
        out("\n--- 所有 data-e2e 元素(可见性) ---")
        try:
            els = page.locator("[data-e2e]")
            seen = set()
            for i in range(els.count()):
                try:
                    e2e = els.nth(i).get_attribute("data-e2e") or ""
                    if e2e in seen:
                        continue
                    seen.add(e2e)
                    vis = els.nth(i).is_visible(timeout=200)
                    tag = els.nth(i).evaluate("e => e.tagName")
                    out(f"  [{'✓' if vis else '✗'}] <{tag}> {e2e}")
                except Exception:
                    pass
        except Exception as e:
            out(f"e2e 枚举失败: {e}")

        out("\n✅ 诊断完成")
    finally:
        browser.stop()
        OUT.write_text("\n".join(lines), encoding="utf-8")
        out(f"(结果已保存到 {OUT})")


if __name__ == "__main__":
    main()
