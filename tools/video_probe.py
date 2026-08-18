"""视频页深度探测:点开评论面板,找出评论输入框/发布按钮/弹幕框的真实选择器。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from douyin_bot.browser import BrowserManager

BASE = Path(__file__).resolve().parent.parent
PROFILE_DIR = BASE / "profiles"
OUT = Path(__file__).resolve().parent / "video-probe.txt"

lines = []


def out(msg=""):
    print(msg, flush=True)
    lines.append(str(msg))


def dump_e2e(page, limit=60):
    out("\n--- 页面所有带 data-e2e 的元素 ---")
    try:
        els = page.locator("[data-e2e]")
        n = els.count()
        out(f"  共 {n} 个,前 {min(n, limit)} 个:")
        seen = set()
        for i in range(min(n, limit)):
            try:
                e2e = els.nth(i).get_attribute("data-e2e") or ""
                if e2e in seen:
                    continue
                seen.add(e2e)
                tag = els.nth(i).evaluate("e => e.tagName")
                txt = ""
                try:
                    txt = (els.nth(i).inner_text() or "").strip()[:30]
                except Exception:
                    pass
                out(f"  <{tag}> data-e2e='{e2e}' text='{txt}'")
            except Exception:
                pass
    except Exception as e:
        out(f"  错误: {e}")


def dump_inputs(page, label):
    out(f"\n--- {label}: 输入类元素 ---")
    for sel in ["input", "textarea", "[contenteditable='true']", "div[contenteditable]"]:
        try:
            locs = page.locator(sel)
            n = locs.count()
            out(f"  {sel}: {n} 个")
            for i in range(min(n, 6)):
                el = locs.nth(i)
                try:
                    tag = el.evaluate("e => e.tagName")
                    ph = el.get_attribute("placeholder") or ""
                    de = el.get_attribute("data-e2e") or ""
                    cls = (el.get_attribute("class") or "")[:50]
                    out(f"    [{i}] <{tag}> ph='{ph}' e2e='{de}' class='{cls}'")
                except Exception:
                    pass
        except Exception as e:
            out(f"  {sel} 错误: {e}")


def main():
    browser = BrowserManager(PROFILE_DIR, headless=False, channel="chrome")
    page = browser.start()
    try:
        # 直接从搜索结果拿一个视频
        page.goto(
            "https://www.douyin.com/search/%E7%BE%8E%E9%A3%9F?type=video",
            wait_until="domcontentloaded",
            timeout=30000,
        )
        page.wait_for_timeout(5000)
        vid = None
        for a in page.locator('a[href*="/video/"]').all():
            href = a.get_attribute("href") or ""
            if "/video/" in href:
                vid = href.split("/video/")[-1].split("?")[0]
                break
        out(f"选用视频: {vid}")

        page.goto(f"https://www.douyin.com/video/{vid}", wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(7000)
        out(f"视频页标题: {page.title()}")
        dump_e2e(page)

        # 找评论按钮并点击
        out("\n--- 尝试打开评论面板 ---")
        clicked = False
        for sel in [
            "[data-e2e*='comment']",
            "div[class*='comment']",
            "svg[data-e2e*='comment']",
        ]:
            try:
                loc = page.locator(sel).first
                if loc.is_visible(timeout=1500):
                    loc.click(timeout=3000)
                    out(f"  点击了: {sel}")
                    clicked = True
                    break
            except Exception:
                continue
        if not clicked:
            out("  未找到评论按钮(可能已自动展开或页面结构不同)")

        page.wait_for_timeout(4000)
        dump_inputs(page, "点击评论按钮后")
        dump_e2e(page, 40)

        # 弹幕:检查播放器区域
        out("\n--- 播放器控制栏相关 ---")
        for sel in [
            "[data-e2e*='danmaku']",
            "input[placeholder*='弹幕']",
            "[class*='danmaku']",
        ]:
            try:
                out(f"  {sel}: {page.locator(sel).count()} 个")
            except Exception as e:
                out(f"  {sel}: {e}")

        out("\n✅ 完成")
    finally:
        browser.stop()
        OUT.write_text("\n".join(lines), encoding="utf-8")
        out(f"\n(结果已保存到 {OUT})")


if __name__ == "__main__":
    main()
