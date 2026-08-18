"""DOM 探测脚本:检查抖音网页版真实页面结构,校准选择器。

流程:首页检测登录 -> (可选)等待扫码 -> 搜索页收集视频链接
     -> 打开第一条视频 -> 探测评论框/发布按钮/弹幕框的真实 DOM。

用法:
    python tools/probe.py                # 完整探测(必要时等扫码登录)
    python tools/probe.py --wait-login 0 # 跳过登录等待
    python tools/probe.py --video 7350... # 指定视频ID
    python tools/probe.py --headless     # 无头模式(易被风控,不推荐)

探测结果会同时写入 tools/probe-output.txt
"""

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from douyin_bot.browser import BrowserManager
from douyin_bot.selectors import (
    AVATAR_CANDIDATES,
    COMMENT_INPUT_CANDIDATES,
    COMMENT_SUBMIT_CANDIDATES,
    DANMAKU_INPUT_CANDIDATES,
)

BASE = Path(__file__).resolve().parent.parent
PROFILE_DIR = BASE / "profiles"
OUT_FILE = Path(__file__).resolve().parent / "probe-output.txt"

_lines = []


def out(msg=""):
    print(msg, flush=True)
    _lines.append(str(msg))


def dump_attrs(page, selector, label, limit=8):
    out(f"\n--- {label}: {selector} ---")
    try:
        locs = page.locator(selector)
        n = locs.count()
        out(f"  匹配数量: {n}")
        for i in range(min(n, limit)):
            el = locs.nth(i)
            try:
                tag = el.evaluate("e => e.tagName")
            except Exception:
                tag = "?"
            ph = ""
            de = ""
            cls = ""
            for attr in ("placeholder", "data-e2e", "class"):
                try:
                    v = el.get_attribute(attr) or ""
                    if attr == "class":
                        cls = v[:50]
                    elif attr == "placeholder":
                        ph = v
                    else:
                        de = v
                except Exception:
                    pass
            out(f"  [{i}] <{tag}> placeholder='{ph}' data-e2e='{de}' class='{cls}'")
    except Exception as e:
        out(f"  错误: {e}")


def wait_login(page, timeout_sec):
    if timeout_sec <= 0:
        return
    page.goto("https://www.douyin.com/", wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(3000)
    for sel in AVATAR_CANDIDATES:
        try:
            if page.locator(sel).first.is_visible(timeout=1200):
                out("✅ 已检测到登录状态")
                return
        except Exception:
            pass
    out("🔐 未登录。请在浏览器窗口扫码登录,等待最多 %d 秒..." % timeout_sec)
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        page.wait_for_timeout(4000)
        for sel in AVATAR_CANDIDATES:
            try:
                if page.locator(sel).first.is_visible(timeout=800):
                    out("✅ 登录成功")
                    return
            except Exception:
                pass
    out("⚠️ 等待登录超时,继续探测(选择器可能不完整)")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", default=None, help="指定视频ID")
    parser.add_argument("--wait-login", type=int, default=180, help="等待登录秒数,0=跳过")
    parser.add_argument("--headless", action="store_true")
    args = parser.parse_args()

    browser = BrowserManager(PROFILE_DIR, headless=args.headless)
    page = browser.start()
    try:
        # 1. 首页 / 登录
        out("=" * 60)
        out("STEP 1: 首页与登录检测")
        wait_login(page, args.wait_login)

        # 2. 搜索页
        out("\n" + "=" * 60)
        out("STEP 2: 搜索页结构")
        page.goto(
            "https://www.douyin.com/search/%E7%BE%8E%E9%A3%9F?type=video",
            wait_until="domcontentloaded",
            timeout=30000,
        )
        page.wait_for_timeout(5000)
        out(f"搜索页 URL: {page.url}")
        out(f"搜索页标题: {page.title()}")
        dump_attrs(page, 'a[href*="/video/"]', "视频链接")

        first_video = None
        try:
            for a in page.locator('a[href*="/video/"]').all()[:5]:
                href = a.get_attribute("href") or ""
                out(f"  链接: {href}")
                if not first_video and "/video/" in href:
                    first_video = href.split("/video/")[-1].split("?")[0]
        except Exception as e:
            out(f"  读取链接失败: {e}")

        # 3. 视频页
        video_id = args.video or first_video
        out("\n" + "=" * 60)
        out(f"STEP 3: 视频页结构 (video_id={video_id})")
        if video_id:
            page.goto(
                f"https://www.douyin.com/video/{video_id}",
                wait_until="domcontentloaded",
                timeout=30000,
            )
            page.wait_for_timeout(6000)
            out(f"视频页 URL: {page.url}")
            for sel in COMMENT_INPUT_CANDIDATES:
                dump_attrs(page, sel, "评论输入候选")
            for sel in COMMENT_SUBMIT_CANDIDATES:
                dump_attrs(page, sel, "发布按钮候选")
            for sel in DANMAKU_INPUT_CANDIDATES:
                dump_attrs(page, sel, "弹幕输入候选")
            out("\n--- 页面上所有输入类元素 ---")
            for sel in ["input", "textarea", "[contenteditable='true']"]:
                dump_attrs(page, sel, sel)
        else:
            out("未找到视频链接,跳过视频页探测")

        out("\n✅ 探测完成")
    finally:
        browser.stop()
        OUT_FILE.write_text("\n".join(_lines), encoding="utf-8")
        out(f"\n(结果已保存到 {OUT_FILE})")


if __name__ == "__main__":
    main()
