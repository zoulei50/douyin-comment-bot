"""关键词搜索与视频收集。

在抖音网页版搜索关键词,通过滚动加载更多结果,
收集视频链接并去重。视频链接格式: https://www.douyin.com/video/{id}
"""

import re
import time
from urllib.parse import quote

from playwright.sync_api import Page

VIDEO_ID_RE = re.compile(r"/video/(\d+)")

# 登录弹窗/验证弹窗的关闭按钮,常见写法都试一遍
LOGIN_MODAL_CLOSE = [
    "svg[data-e2e*='login-close']",
    "[data-e2e='login-close']",
    "div[class*='close'] svg",
    "i[class*='icon-close']",
]


def close_login_modal(page: Page, log=None):
    """尝试关掉登录弹窗(若有)。"""
    try:
        page.keyboard.press("Escape")
        page.wait_for_timeout(800)
    except Exception:
        pass
    for sel in LOGIN_MODAL_CLOSE:
        try:
            loc = page.locator(sel).first
            if loc.is_visible(timeout=800):
                loc.click(timeout=2000)
                if log:
                    log("已关闭登录弹窗")
                page.wait_for_timeout(1000)
                return
        except Exception:
            continue


def _collect_links(page: Page) -> set:
    """从当前页面收集所有视频 id。"""
    ids = set()
    try:
        for a in page.locator('a[href*="/video/"]').all():
            href = a.get_attribute("href") or ""
            m = VIDEO_ID_RE.search(href)
            if m:
                ids.add(m.group(1))
    except Exception:
        pass
    return ids


def is_captcha_page(page: Page) -> bool:
    """判断当前页面是否抖音滑块验证码中间页。"""
    try:
        if "验证码" in page.title():
            return True
        # 验证码页特征:root 遮罩 + bytedance 验证 iframe
        if page.locator("#root iframe[src*='bytedance.com']").count() > 0:
            return True
    except Exception:
        pass
    return False


def wait_captcha_resolved(page: Page, log=None, timeout_sec=300) -> bool:
    """检测到验证码时,提示用户在浏览器窗口手动拖滑块,等待页面恢复。

    滑块验证通过后页面会自动刷新,此时搜索内容才会出现。
    返回 True 表示已通过,False 表示等待超时。
    """
    if not is_captcha_page(page):
        return True
    if log:
        log("⚠️⚠️⚠️  检测到抖音滑块验证 ⚠️⚠️⚠️")
        log("   请在【弹出的浏览器窗口】中拖动滑块完成验证(通常只需一次),")
        log("   程序会自动等待验证通过并继续...")
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        page.wait_for_timeout(5000)
        if not is_captcha_page(page) and len(_collect_links(page)) > 0:
            if log:
                log("   ✅ 验证已通过,继续执行")
            return True
    if log:
        log("   ❌ 等待验证超时(5分钟),请重新运行并尽快完成滑块验证")
    return False


def search_keyword(page: Page, keyword: str, max_videos: int, log=None) -> list:
    """搜索关键词,返回 [(video_id, url)] 列表。"""
    url = f"https://www.douyin.com/search/{quote(keyword)}?type=video"
    if log:
        log(f"🔍 搜索关键词: {keyword} -> {url}")

    page.goto(url, wait_until="domcontentloaded", timeout=30000)
    close_login_modal(page, log)
    page.wait_for_timeout(4000)  # 等首屏结果渲染

    # 若出现滑块验证码,提示用户手动完成
    if not wait_captcha_resolved(page, log):
        return []

    found = _collect_links(page)
    if log:
        log(f"   首屏发现 {len(found)} 个视频")

    # 滚动加载更多,直到达到数量上限或连续滚动无新增
    empty_scrolls = 0
    for i in range(40):
        if len(found) >= max_videos:
            break
        try:
            page.mouse.wheel(0, 2500)
        except Exception:
            page.evaluate("window.scrollBy(0, 2500)")
        page.wait_for_timeout(2000)
        new_ids = _collect_links(page)
        added = new_ids - found
        found |= new_ids
        if log and added:
            log(f"   第 {i + 1} 次滚动,新增 {len(added)} 个视频")
        if not added:
            empty_scrolls += 1
            if empty_scrolls >= 4:
                break
        else:
            empty_scrolls = 0

    # 转成 (id, url),按搜索页顺序优先(用 dict 去重保序)
    ordered = list(dict.fromkeys(found))
    result = [
        (vid, f"https://www.douyin.com/video/{vid}")
        for vid in ordered[:max_videos]
    ]
    if log:
        log(f"   关键词「{keyword}」共收集 {len(result)} 条视频")
    return result
