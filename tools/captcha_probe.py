"""检查抖音搜索页的"验证码中间页"到底是什么内容。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from douyin_bot.browser import BrowserManager

BASE = Path(__file__).resolve().parent.parent
PROFILE_DIR = BASE / "profiles"
OUT = Path(__file__).resolve().parent / "captcha-probe.txt"

lines = []


def out(msg=""):
    print(msg, flush=True)
    lines.append(str(msg))


def main():
    browser = BrowserManager(PROFILE_DIR, headless=False)
    page = browser.start()
    try:
        out("打开搜索页...")
        page.goto(
            "https://www.douyin.com/search/%E7%BE%8E%E9%A3%9F?type=video",
            wait_until="domcontentloaded",
            timeout=30000,
        )
        page.wait_for_timeout(4000)
        out(f"标题: {page.title()}")
        out(f"URL: {page.url}")

        # 页面可见文本(截取前 800 字符)
        try:
            text = page.locator("body").inner_text(timeout=5000)
            out("--- body 文本(前800字) ---")
            out(text.strip()[:800])
        except Exception as e:
            out(f"读取文本失败: {e}")

        # iframe(验证码常在 iframe 里)
        out("\n--- iframe ---")
        try:
            for i, f in enumerate(page.frames):
                out(f"  frame[{i}]: {f.url[:120]}")
        except Exception as e:
            out(f"  {e}")

        # 按钮
        out("\n--- 按钮 ---")
        try:
            for b in page.locator("button").all()[:10]:
                try:
                    out(f"  button: '{b.inner_text()[:40]}'")
                except Exception:
                    pass
        except Exception:
            pass

        # 等待 15 秒看是否自动跳转
        out("\n等待 15 秒观察是否自动跳转...")
        for i in range(5):
            page.wait_for_timeout(3000)
            try:
                n = page.locator('a[href*="/video/"]').count()
            except Exception:
                n = -1
            out(f"  +{(i + 1) * 3}s 标题='{page.title()}' 视频链接数={n}")
            if n > 0:
                break

        out("\n✅ 探测完成")
    finally:
        browser.stop()
        OUT.write_text("\n".join(lines), encoding="utf-8")
        out(f"(结果已保存到 {OUT})")


if __name__ == "__main__":
    main()
