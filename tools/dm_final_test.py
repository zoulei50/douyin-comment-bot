"""直接测试 send_danmaku 函数。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from douyin_bot.browser import BrowserManager
from douyin_bot.commenter import goto_video, send_danmaku

BASE = Path(__file__).resolve().parent.parent
PROFILE_DIR = BASE / "profiles"
OUT = Path(__file__).resolve().parent / "dm-final.txt"

lines = []


def log(msg):
    print(msg, flush=True)
    lines.append(str(msg))


def main():
    vid = sys.argv[1] if len(sys.argv) > 1 else "7674173375099724282"
    browser = BrowserManager(PROFILE_DIR, headless=False, channel="chrome")
    page = browser.start()
    try:
        url = f"https://www.douyin.com/video/{vid}"
        cfg = {"type_interval_ms": [60, 150]}
        if not goto_video(page, url, log):
            log("视频页加载失败")
            return
        ok = send_danmaku(page, "666", cfg, log)
        log(f"\n结果: {'✅ 弹幕发送成功' if ok else '❌ 弹幕未发送/跳过'}")
    finally:
        browser.stop()
        OUT.write_text("\n".join(lines), encoding="utf-8")
        log(f"(结果已保存到 {OUT})")


if __name__ == "__main__":
    main()
