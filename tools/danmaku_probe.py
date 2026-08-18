"""弹幕功能探测:找出播放器里弹幕输入框的真实结构并测试发送。"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from douyin_bot.browser import BrowserManager
from douyin_bot import selectors as S

BASE = Path(__file__).resolve().parent.parent
PROFILE_DIR = BASE / "profiles"
OUT = Path(__file__).resolve().parent / "danmaku-probe.txt"

lines = []


def out(msg=""):
    print(msg, flush=True)
    lines.append(str(msg))


def dump_region(page, selector, label, limit=6):
    out(f"\n--- {label}: {selector} ---")
    try:
        els = page.locator(selector)
        n = els.count()
        out(f"  数量: {n}")
        for i in range(min(n, limit)):
            el = els.nth(i)
            try:
                tag = el.evaluate("e => e.tagName")
                ph = el.get_attribute("placeholder") or ""
                de = el.get_attribute("data-e2e") or ""
                cls = (el.get_attribute("class") or "")[:60]
                vis = el.is_visible(timeout=300)
                out(f"  [{i}] <{tag}> 可见={vis} ph='{ph}' e2e='{de}' class='{cls}'")
            except Exception:
                pass
    except Exception as e:
        out(f"  错误: {e}")


def main():
    vid = sys.argv[1] if len(sys.argv) > 1 else "7674173375099724282"
    browser = BrowserManager(PROFILE_DIR, headless=False, channel="chrome")
    page = browser.start()
    try:
        page.goto(f"https://www.douyin.com/video/{vid}", wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(8000)
        out(f"标题: {page.title()}")
        out(f"danmaku-container 数: {page.locator(S.DANMAKU_CONTAINER).count()}")

        # 悬停播放器,让控制栏(含弹幕输入)显示
        player = page.locator(S.PLAYER_CONTAINER).first
        try:
            player.hover()
            page.wait_for_timeout(1500)
            out("已悬停播放器")
        except Exception as e:
            out(f"悬停失败: {e}")

        # 检查弹幕输入候选
        for sel in S.DANMAKU_INPUT_CANDIDATES:
            dump_region(page, sel, "弹幕输入候选")

        # 检查播放器区域所有输入
        dump_region(page, f"{S.PLAYER_CONTAINER} input", "播放器内 input")
        dump_region(page, f"{S.PLAYER_CONTAINER} [contenteditable]", "播放器内 contenteditable")
        dump_region(page, f"{S.DANMAKU_CONTAINER} input", "弹幕容器内 input")

        # 如果有输入框,测试输入+回车
        inp = None
        for sel in S.DANMAKU_INPUT_CANDIDATES:
            try:
                loc = page.locator(sel).first
                if loc.is_visible(timeout=800):
                    inp = loc
                    break
            except Exception:
                pass
        if inp:
            out("\n找到弹幕输入框,测试输入...")
            inp.click()
            for ch in "弹幕测试666":
                inp.type(ch, delay=60)
            page.wait_for_timeout(1000)
            try:
                val = inp.evaluate("e => e.value || e.innerText")
                out(f"输入框内容: '{val}'")
            except Exception:
                pass
            page.keyboard.press("Enter")
            page.wait_for_timeout(2000)
            try:
                val2 = inp.evaluate("e => e.value || e.innerText")
                out(f"回车后输入框内容: '{val2}'")
                if not val2:
                    out("✅ 输入框已清空,弹幕很可能已发送")
            except Exception:
                pass
        else:
            out("\n⚠️ 未找到弹幕输入框")

        shot = Path(__file__).resolve().parent / "danmaku-shot.png"
        page.screenshot(path=str(shot))
        out(f"截图: {shot}")

        out("\n✅ 完成")
    finally:
        browser.stop()
        OUT.write_text("\n".join(lines), encoding="utf-8")
        out(f"(结果已保存到 {OUT})")


if __name__ == "__main__":
    main()
