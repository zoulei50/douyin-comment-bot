"""聚焦诊断:评论输入是否生效 + 发布按钮的真实形态。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from douyin_bot.browser import BrowserManager

BASE = Path(__file__).resolve().parent.parent
PROFILE_DIR = BASE / "profiles"
OUT = Path(__file__).resolve().parent / "diag3.txt"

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

        # 1. 点击输入容器
        trigger = page.locator("div.comment-input-inner-container").first
        out(f"输入容器可见: {trigger.is_visible(timeout=2000)}")
        trigger.click()
        page.wait_for_timeout(2000)

        # 2. 找编辑器并输入
        ed = page.locator("div.public-DraftEditor-content").first
        out(f"编辑器可见: {ed.is_visible(timeout=2000)}")
        ed.click()
        page.wait_for_timeout(500)
        for ch in "这是自动化测试文本ABC123":
            ed.type(ch, delay=40)
        page.wait_for_timeout(1500)

        # 3. 确认编辑器内容
        try:
            txt = ed.inner_text()
            out(f"编辑器内文本: '{txt}'")
        except Exception as e:
            out(f"读文本失败: {e}")

        # 4. 输入容器区域的完整 HTML(看发布按钮)
        out("\n--- comment-input-inner-container 内部 HTML ---")
        try:
            html = page.locator("div.comment-input-inner-container").first.evaluate(
                "e => e.parentElement.outerHTML"
            )[:1500]
            out(html)
        except Exception as e:
            out(f"读取失败: {e}")

        # 5. 任何包含 发布/发送 文字的元素
        out("\n--- 含'发布'/'发送'文字的元素 ---")
        for word in ["发布", "发送"]:
            try:
                els = page.locator(f"text={word}")
                n = els.count()
                out(f"text={word}: {n} 个")
                for i in range(min(n, 5)):
                    try:
                        el = els.nth(i)
                        tag = el.evaluate("e => e.tagName")
                        vis = el.is_visible(timeout=300)
                        cls = (el.get_attribute("class") or "")[:50]
                        out(f"  [{i}] <{tag}> 可见={vis} class='{cls}'")
                        if vis:
                            out(f"      outerHTML: {el.evaluate('e=>e.outerHTML')[:300]}")
                    except Exception:
                        pass
            except Exception as e:
                out(f"  {word}: {e}")

        # 6. 输入容器右侧区域(发布按钮通常在这)
        out("\n--- commentInput-right-ct 相关 ---")
        try:
            els = page.locator("[class*='commentInput-right']")
            out(f"数量: {els.count()}")
            for i in range(min(els.count(), 3)):
                html = els.nth(i).evaluate("e => e.outerHTML")[:800]
                out(f"[{i}] {html}")
        except Exception as e:
            out(f"{e}")

        out("\n✅ 完成")
    finally:
        browser.stop()
        OUT.write_text("\n".join(lines), encoding="utf-8")
        out(f"(结果已保存到 {OUT})")


if __name__ == "__main__":
    main()
