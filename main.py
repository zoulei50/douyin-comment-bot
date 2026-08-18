"""抖音网页版评论/弹幕助手 - 主入口

用法:
    python main.py                 # 正常执行(按 config.yaml 配置)
    python main.py --dry-run       # 只收集视频,不发评论/弹幕(试运行)
    python main.py --keyword 美食   # 只搜索指定关键词(可重复)
    python main.py --max 5         # 临时覆盖每天处理上限

首次运行会弹出浏览器窗口,请在窗口里扫码登录抖音,登录态会自动保存。
"""

import argparse
import random
import sys
import time
from pathlib import Path

import yaml

from douyin_bot.browser import BrowserManager, human_delay
from douyin_bot.commenter import goto_video, send_comment, send_danmaku, send_like
from douyin_bot.searcher import search_keyword
from douyin_bot.storage import Storage

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.yaml"
PROFILE_DIR = BASE_DIR / "profiles"
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "processed.json"


def log(msg: str):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def load_config() -> dict:
    with open(CONFIG_PATH, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    if not cfg.get("keywords"):
        print("config.yaml 里没有配置 keywords,请先填写关键词。")
        sys.exit(1)
    return cfg


def ensure_login(page, timeout_sec=300) -> bool:
    """确认已登录;未登录则等待用户扫码。"""
    from douyin_bot.selectors import AVATAR_CANDIDATES
    from douyin_bot.searcher import close_login_modal

    page.goto("https://www.douyin.com/", wait_until="domcontentloaded", timeout=30000)
    close_login_modal(page, log)
    page.wait_for_timeout(2500)

    for sel in AVATAR_CANDIDATES:
        try:
            if page.locator(sel).first.is_visible(timeout=1500):
                log("✅ 已检测到登录状态")
                return True
        except Exception:
            pass

    log("🔐 未检测到登录,请在弹出的浏览器窗口里扫码登录抖音...")
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        page.wait_for_timeout(5000)
        for sel in AVATAR_CANDIDATES:
            try:
                if page.locator(sel).first.is_visible(timeout=800):
                    log("✅ 登录成功")
                    return True
            except Exception:
                pass
        # 页面可能被重定向,重新加载一次
        if page.url != "https://www.douyin.com/":
            page.goto("https://www.douyin.com/", wait_until="domcontentloaded")
            page.wait_for_timeout(2000)
    log("❌ 等待登录超时,请重新运行。")
    return False


def pick_template(templates, keyword: str) -> str:
    text = random.choice(templates)
    return text.replace("{keyword}", keyword)


def main():
    parser = argparse.ArgumentParser(description="抖音网页版评论/弹幕助手")
    parser.add_argument("--dry-run", action="store_true", help="只收集视频,不发评论/弹幕")
    parser.add_argument("--keyword", action="append", help="只处理指定关键词(可多次使用)")
    parser.add_argument("--max", type=int, help="临时覆盖每天处理上限")
    args = parser.parse_args()

    cfg = load_config()
    keywords = args.keyword or cfg["keywords"]
    daily_max = args.max or cfg.get("daily_max_videos", 15)
    dry_run = args.dry_run

    storage = Storage(DB_PATH)
    log(f"📦 历史记录: {storage.summary()}")

    browser = BrowserManager(
        PROFILE_DIR,
        headless=cfg.get("headless", False),
        proxy_server=cfg.get("proxy", "") or "",
        channel=cfg.get("browser_channel", "") or "",
    )
    page = browser.start()

    try:
        if not ensure_login(page):
            return

        processed_today = 0
        skipped = {"重复": 0, "今日上限": 0, "失败": 0}

        for keyword in keywords:
            if processed_today >= daily_max:
                log(f"🛑 已达到今日上限 {daily_max} 条,停止。")
                break

            videos = search_keyword(page, keyword, cfg.get("max_videos_per_keyword", 10), log)
            if not videos:
                log(f"   关键词「{keyword}」没有收集到视频")
                continue

            for vid, url in videos:
                if processed_today >= daily_max:
                    log(f"🛑 已达到今日上限 {daily_max} 条,停止。")
                    break

                video_done = False  # 任一互动(点赞/评论/弹幕)成功即算处理过该视频

                # 打开视频页(每个视频只打开一次,点赞/评论/弹幕在同一页完成,
                # 避免反复刷新页面导致点赞等状态失效)
                if not dry_run:
                    if not goto_video(page, url, log):
                        skipped["失败"] += 1
                        log(f"   ❌ 视频页加载失败: {url}")
                        human_delay(cfg["delay_between_videos"], log, "下一条视频前")
                        continue

                # ---- 点赞 ----
                if cfg.get("enable_likes", True):
                    try:
                        if storage.already_done(vid, "like"):
                            skipped["重复"] += 1
                            log(f"   ⏭️ 视频 {vid} 已点过赞,跳过")
                        else:
                            if dry_run:
                                log(f"   [试运行] 准备点赞 {vid}")
                                ok = True
                            else:
                                ok = send_like(page, cfg, log)
                            if ok:
                                if not dry_run:
                                    storage.mark_done(vid, "like", keyword, url)
                                video_done = True
                    except Exception as e:
                        skipped["失败"] += 1
                        log(f"   ❌ 处理点赞时出错: {e}")

                # ---- 评论 ----
                if cfg.get("enable_comments", True):
                    try:
                        if storage.already_done(vid, "comment"):
                            skipped["重复"] += 1
                            log(f"   ⏭️ 视频 {vid} 已评论过,跳过")
                        else:
                            text = pick_template(cfg["comment_templates"], keyword)
                            human_delay(cfg["delay_before_type"], log, "阅读视频")
                            ok = True
                            if dry_run:
                                log(f"   [试运行] 准备评论 {vid}: {text}")
                            else:
                                ok = send_comment(page, text, cfg, log)
                            if ok:
                                if not dry_run:
                                    storage.mark_done(vid, "comment", keyword, url)
                                video_done = True
                    except Exception as e:
                        skipped["失败"] += 1
                        log(f"   ❌ 处理评论时出错: {e}")

                # ---- 弹幕 ----
                if cfg.get("enable_danmaku", False):
                    try:
                        if storage.already_done(vid, "danmaku"):
                            skipped["重复"] += 1
                            log(f"   ⏭️ 视频 {vid} 已发过弹幕,跳过")
                        else:
                            dtext = pick_template(cfg["danmaku_templates"], keyword)
                            if dry_run:
                                log(f"   [试运行] 准备弹幕 {vid}: {dtext}")
                            else:
                                ok = send_danmaku(page, dtext, cfg, log)
                                if ok:
                                    storage.mark_done(vid, "danmaku", keyword, url)
                                    video_done = True
                    except Exception as e:
                        skipped["失败"] += 1
                        log(f"   ❌ 处理弹幕时出错: {e}")

                if video_done:
                    processed_today += 1

                # ---- 视频之间随机等待 ----
                if processed_today < daily_max:
                    human_delay(cfg["delay_between_videos"], log, "下一条视频前")

        log("=" * 50)
        log(f"🎉 执行完毕。今日已处理 {processed_today} 条,{skipped}")
        log(f"📦 记录: {storage.summary()}")
        log("数据保存在 data/processed.json")

    finally:
        browser.stop()


if __name__ == "__main__":
    main()
