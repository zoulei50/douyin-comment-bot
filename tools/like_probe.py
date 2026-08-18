"""探测点赞按钮结构:如何识别已点赞状态,点击后状态如何变化。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from douyin_bot.browser import BrowserManager

BASE = Path(__file__).resolve().parent.parent
PROFILE_DIR = BASE / "profiles"
OUT = Path(__file__).resolve().parent / "like-probe.txt"

lines = []


def out(msg=""):
    print(msg, flush=True)
    lines.append(str(msg))


def digg_info(page):
    try:
        el = page.locator("div[data-e2e='video-player-digg']").first
        return el.evaluate(
            """e => {
                const svg = e.querySelector('svg');
                const path = svg ? svg.querySelector('path') : null;
                const fill = path ? getComputedStyle(path).fill : null;
                return {
                    cls: (e.className || '').toString(),
                    ariaPressed: e.getAttribute('aria-pressed'),
                    innerText: (e.innerText || '').trim().slice(0, 10),
                    svgFill: fill,
                    svgPathCount: e.querySelectorAll('path').length,
                    html: e.outerHTML.slice(0, 600),
                };
            }"""
        )
    except Exception as e:
        return {"err": str(e)[:60]}


def main():
    vid = sys.argv[1] if len(sys.argv) > 1 else "7674173375099724282"
    browser = BrowserManager(PROFILE_DIR, headless=False, channel="chrome")
    page = browser.start()
    try:
        page.goto(f"https://www.douyin.com/video/{vid}", wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(8000)

        out("--- 点赞按钮初始状态 ---")
        info = digg_info(page)
        for k, v in info.items():
            out(f"  {k}: {v}")

        # 点击点赞
        try:
            el = page.locator("div[data-e2e='video-player-digg']").first
            el.click(timeout=4000)
            out("\n已点击点赞按钮")
        except Exception as e:
            out(f"点击失败: {e}")
        page.wait_for_timeout(2000)

        out("\n--- 点击后状态 ---")
        info2 = digg_info(page)
        for k, v in info2.items():
            out(f"  {k}: {v}")

        # 再点一次(取消点赞),确认状态能变回去
        try:
            page.locator("div[data-e2e='video-player-digg']").first.click(timeout=4000)
            out("\n已再次点击(取消点赞)")
        except Exception as e:
            out(f"二次点击失败: {e}")
        page.wait_for_timeout(2000)
        out("\n--- 取消后状态 ---")
        info3 = digg_info(page)
        for k, v in info3.items():
            out(f"  {k}: {v}")

        out("\n✅ 完成")
    finally:
        browser.stop()
        OUT.write_text("\n".join(lines), encoding="utf-8")
        out(f"(结果已保存到 {OUT})")


if __name__ == "__main__":
    main()
