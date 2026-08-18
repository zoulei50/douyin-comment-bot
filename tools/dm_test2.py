"""组合测试:尝试让弹幕输入框显示(点击视频/悬停/JS强制),然后发送弹幕。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from douyin_bot.browser import BrowserManager

BASE = Path(__file__).resolve().parent.parent
PROFILE_DIR = BASE / "profiles"
OUT = Path(__file__).resolve().parent / "dm-test2.txt"

lines = []


def out(msg=""):
    print(msg, flush=True)
    lines.append(str(msg))


def check_visibility(page):
    try:
        loc = page.locator("div.danmakuInputContainer").first
        vis = loc.is_visible(timeout=500)
        display = loc.evaluate("e => getComputedStyle(e).display")
        op = loc.evaluate("e => getComputedStyle(e).opacity")
        return vis, f"display={display} opacity={op}"
    except Exception as e:
        return False, str(e)


def main():
    vid = sys.argv[1] if len(sys.argv) > 1 else "7674173375099724282"
    browser = BrowserManager(PROFILE_DIR, headless=False, channel="chrome")
    page = browser.start()
    try:
        page.goto(f"https://www.douyin.com/video/{vid}", wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(8000)

        vis, info = check_visibility(page)
        out(f"初始: 可见={vis} ({info})")

        # 尝试1:悬停播放器
        try:
            page.locator("[data-e2e='player-container']").first.hover()
            page.wait_for_timeout(1500)
            vis, info = check_visibility(page)
            out(f"悬停后: 可见={vis} ({info})")
        except Exception as e:
            out(f"悬停失败: {e}")

        # 尝试2:点击视频画面切换控制栏显示
        try:
            page.locator("[data-e2e='player-container'] video").first.click(
                position={"x": 400, "y": 300}, timeout=3000
            )
            page.wait_for_timeout(1500)
            page.locator("[data-e2e='player-container']").first.hover()
            page.wait_for_timeout(1500)
            vis, info = check_visibility(page)
            out(f"点击画面后: 可见={vis} ({info})")
        except Exception as e:
            out(f"点击画面失败: {e}")

        # 尝试3:点击弹幕开关
        try:
            sw = page.locator("input.semi-switch-native-control[role='switch']").first
            out(f"弹幕开关 checked={sw.get_attribute('checked')} aria-checked={sw.get_attribute('aria-checked')}")
            sw.click()
            page.wait_for_timeout(1500)
            out(f"点击开关后 aria-checked={sw.get_attribute('aria-checked')}")
            page.locator("[data-e2e='player-container']").first.hover()
            page.wait_for_timeout(1500)
            vis, info = check_visibility(page)
            out(f"开关切换后: 可见={vis} ({info})")
        except Exception as e:
            out(f"开关操作失败: {e}")

        # 尝试4:JS 强制显示输入容器
        try:
            page.evaluate("""() => {
                const c = document.querySelector('div.danmakuInputContainer');
                if (!c) return;
                c.style.cssText = 'display:flex !important;visibility:visible !important;opacity:1 !important;position:fixed !important;left:100px;top:120px;z-index:99999;';
                const inp = c.querySelector('input');
                if (inp) inp.style.cssText = 'display:block !important;visibility:visible !important;opacity:1 !important;width:300px;height:40px;';
                const send = [...document.querySelectorAll('div')].find(d => d.textContent.trim() === '发送');
                if (send) send.style.cssText = 'display:block !important;visibility:visible !important;opacity:1 !important;position:fixed !important;left:420px;top:120px;z-index:99999;';
            }""")
            page.wait_for_timeout(1500)
            vis, info = check_visibility(page)
            out(f"JS强制后: 可见={vis} ({info})")
            inp = page.locator("div.danmakuInputContainer input").first
            out(f"输入框可见: {inp.is_visible(timeout=1000)}")
        except Exception as e:
            out(f"JS 强制显示失败: {e}")

        # 输入并发送
        inp = page.locator("div.danmakuInputContainer input").first
        try:
            inp.click()
            for ch in "666":
                inp.type(ch, delay=80)
            page.wait_for_timeout(800)
            out(f"输入内容: '{inp.evaluate('e => e.value')}'")
        except Exception as e:
            out(f"输入失败: {e}")

        # 点发送按钮
        try:
            send = page.evaluate(
                """() => {
                    const els = [...document.querySelectorAll('div')];
                    const b = els.find(d => d.textContent.trim() === '发送');
                    if (b) { b.click(); return '已点击发送'; }
                    return '未找到发送按钮';
                }"""
            )
            out(f"发送: {send}")
        except Exception as e:
            out(f"点击发送失败: {e},尝试回车")
            page.keyboard.press("Enter")
        page.wait_for_timeout(2500)

        try:
            val = inp.evaluate("e => e.value")
            out(f"发送后输入框: '{val}'")
            if not val:
                out("✅ 输入框已清空 → 弹幕已发送!")
        except Exception:
            out("输入框已不存在(可能已发送)")

        shot = Path(__file__).resolve().parent / "dm2-shot.png"
        page.screenshot(path=str(shot))
        out(f"截图: {shot}")
    finally:
        browser.stop()
        OUT.write_text("\n".join(lines), encoding="utf-8")
        out(f"(结果已保存到 {OUT})")


if __name__ == "__main__":
    main()
