"""评论与弹幕发送。

每个视频:打开视频页 -> 展开评论面板 -> 输入评论 -> 点发布 -> 验证并记录。
弹幕:悬停播放器显示弹幕输入框;只有视频开启弹幕功能才有,没有就跳过。
"""

import random
import time

from playwright.sync_api import Page

from . import selectors as S


def find_visible(page: Page, candidates, timeout=2500, exclude_e2e_prefixes=("detail-video",)):
    """返回第一个可见的候选元素,找不到返回 None。

    exclude_e2e_prefixes:跳过 data-e2e 以这些前缀开头的元素
    (例如 detail-video-publish-time"发布时间"是"发布"文字的干扰项)。
    """
    for sel in candidates:
        try:
            loc = page.locator(sel).first
            if loc.is_visible(timeout=timeout):
                # 排除干扰元素
                try:
                    e2e = loc.get_attribute("data-e2e") or ""
                    if any(e2e.startswith(p) for p in exclude_e2e_prefixes):
                        continue
                except Exception:
                    pass
                return loc
        except Exception:
            continue
    return None


def type_human(page: Page, loc, text, interval_ms=(80, 250)):
    """像真人一样逐个字符输入。"""
    try:
        loc.click()
    except Exception:
        pass
    for ch in text:
        loc.type(ch, delay=random.randint(*interval_ms))
    page.wait_for_timeout(random.randint(500, 1200))


def wait_video_ready(page: Page, log=None):
    """等待视频页主体加载完成(评论区是懒加载的,要多等一会儿);
    若出现验证码,等待用户手动通过。"""
    from .searcher import is_captcha_page, wait_captcha_resolved

    page.wait_for_timeout(3000)
    if is_captcha_page(page):
        if not wait_captcha_resolved(page, log):
            return False
    # 等待 video / 评论图标 / 评论列表出现,最多 25 秒
    deadline = time.time() + 25
    while time.time() < deadline:
        try:
            if page.locator("video").count() > 0:
                # 视频有了,再等评论区懒加载
                if page.locator(S.COMMENT_LIST).count() > 0 or find_visible(
                    page, S.COMMENT_PANEL_OPEN, timeout=1200
                ):
                    return True
        except Exception:
            pass
        page.wait_for_timeout(1500)
    # 兜底:滚动页面触发懒加载
    try:
        page.mouse.wheel(0, 1200)
        page.wait_for_timeout(2000)
        page.mouse.wheel(0, -1200)
        page.wait_for_timeout(1000)
    except Exception:
        pass
    return True


def open_comment_panel(page: Page, log=None):
    """点击评论图标展开评论面板。"""
    btn = find_visible(page, S.COMMENT_PANEL_OPEN, timeout=3000)
    if not btn:
        if log:
            log("   ⚠️ 未找到评论图标(评论区可能已展开)")
        return False
    try:
        btn.click()
        if log:
            log("   展开评论面板")
        page.wait_for_timeout(1800)
        return True
    except Exception:
        return False


def find_comment_input(page: Page, log=None) -> object:
    """多轮尝试找到评论输入框:
    1) 直接找编辑器
    2) 点输入触发区(comment-input-inner-container)
    3) 点评论图标(feed-comment-icon,适用于笔记页)
    4) 滚动后重试
    """
    for attempt in range(3):
        inp = find_visible(page, S.COMMENT_INPUT_CANDIDATES, timeout=2500)
        if inp:
            return inp

        if attempt == 0:
            # 点输入触发区激活编辑器
            trigger = find_visible(page, S.COMMENT_INPUT_TRIGGER, timeout=2500)
            if trigger:
                try:
                    trigger.click()
                    if log:
                        log("   点击评论输入区")
                    page.wait_for_timeout(1800)
                    continue
                except Exception:
                    pass
            # 没有触发区:尝试点评论图标(笔记页等)
            open_comment_panel(page, log)
        elif attempt == 1:
            open_comment_panel(page, log)
        else:
            # 滚动触发懒加载后再试
            try:
                page.mouse.wheel(0, 1500)
                page.wait_for_timeout(2000)
                page.mouse.wheel(0, -1500)
                page.wait_for_timeout(1500)
            except Exception:
                pass
            open_comment_panel(page, log)
    return None


def goto_video(page: Page, video_url: str, log=None) -> bool:
    """打开视频页并等待加载完成。每个视频只调用一次,
    之后的点赞/评论/弹幕都在当前页面完成,避免刷新导致状态失效。"""
    page.goto(video_url, wait_until="domcontentloaded", timeout=30000)
    return wait_video_ready(page, log)


def send_comment(page: Page, text: str, cfg, log=None) -> bool:
    """在当前已打开的视频页上发送一条评论,成功返回 True。"""
    from .searcher import close_login_modal

    close_login_modal(page, log)

    inp = find_comment_input(page, log)
    if not inp:
        if log:
            log("   ⚠️ 未找到评论输入框,跳过")
        return False

    if log:
        log(f"   💬 输入评论: {text}")
    type_human(page, inp, text, cfg.get("type_interval_ms", [80, 250]))

    # 发布:先找"发布"按钮(输入后出现),找不到就回车/ctrl+回车
    page.wait_for_timeout(1200)  # 等发布按钮渲染
    btn = find_visible(page, S.COMMENT_SUBMIT_CANDIDATES, timeout=2500)
    if btn:
        try:
            btn.click()
            if log:
                log("   已点击发布按钮")
        except Exception:
            page.keyboard.press("Enter")
    else:
        if log:
            log("   未找到发布按钮,尝试回车")
        page.keyboard.press("Enter")
        page.wait_for_timeout(1200)
        # 回车后如果文字还在输入框里,再试 Ctrl+Enter
        try:
            editor_text = inp.inner_text()
            if text in editor_text:
                page.keyboard.press("Control+Enter")
        except Exception:
            pass

    # 验证:评论出现在评论区,或输入框已被清空(两者都是发布成功的信号)
    page.wait_for_timeout(3000)
    try:
        cnt = page.locator(f"{S.COMMENT_LIST}:has-text('{text}')").count()
        if cnt > 0:
            if log:
                log("   ✅ 评论已发布(评论区可见)")
            return True
    except Exception:
        pass
    try:
        editor_text = inp.inner_text()
        if editor_text.strip() == "":
            if log:
                log("   ✅ 评论已发布(输入框已清空)")
            return True
    except Exception:
        pass
    if log:
        log("   ❓ 未能确认评论是否发布(可能被吞/需人工验证)")
    return False


def send_like(page: Page, cfg, log=None) -> bool:
    """在当前已打开的视频页上点赞。已点过赞的自动跳过。"""
    # 等点赞按钮出现(最多 20 秒)
    digg = None
    for _ in range(8):
        try:
            digg = page.locator(S.LIKE_BUTTON).first
            if digg.count() > 0:
                break
        except Exception:
            pass
        page.wait_for_timeout(2500)
    if not digg or digg.count() == 0:
        if log:
            log("   ⚠️ 未找到点赞按钮,跳过")
        return False

    state = "unknown"
    try:
        state = digg.get_attribute("data-e2e-state") or ""
    except Exception:
        pass
    if "is-digged" in state:
        if log:
            log("   ❤️ 该视频已点过赞,跳过")
        return True  # 已赞,视为完成

    if log:
        log("   ❤️ 点赞...")
    # 优先真实点击(更接近真人);不可见或被拦截时用 JS 点击(React 照常响应)
    clicked = False
    try:
        if digg.is_visible(timeout=1500):
            digg.click(timeout=3000)
            clicked = True
    except Exception:
        pass
    if not clicked:
        try:
            page.evaluate(
                """() => {
                    const el = document.querySelector("div[data-e2e='video-player-digg']");
                    if (el) el.click();
                }"""
            )
        except Exception:
            if log:
                log("   ❌ 点击点赞失败")
            return False

    # 验证:状态翻转为已赞
    page.wait_for_timeout(2000)
    try:
        new_state = page.locator(S.LIKE_BUTTON).first.get_attribute("data-e2e-state") or ""
        if "is-digged" in new_state:
            if log:
                log("   ✅ 点赞成功")
            return True
    except Exception:
        pass
    if log:
        log("   ❓ 未能确认点赞是否成功")
    return False


def send_danmaku(page: Page, text: str, cfg, log=None) -> bool:
    """在当前已打开的视频页上发送弹幕(仿照评论流程)。

    网页版机制:视频开启弹幕时,播放器会挂载"弹幕设置"面板
    (danmu-setting-box),里面有输入框和发送按钮;该面板约 5~15 秒后
    自动出现(期间不要悬停播放器,悬停会触发沉浸模式隐藏面板)。
    找不到面板 = 该视频未开启弹幕(网页版),自动跳过。
    """
    # 等待弹幕面板/输入框出现(最长约 60 秒,挂载时机不稳定)
    inp = None
    for i in range(20):
        try:
            loc = page.locator("input[placeholder*='弹幕']").first
            if loc.is_visible(timeout=1000):
                inp = loc
                break
            # 面板在 DOM 但未显示:JS 强制显示后使用
            if page.locator(S.DANMAKU_PANEL).count() > 0:
                page.evaluate(
                    """() => {
                        const box = document.querySelector('div.danmu-setting-box');
                        if (!box) return;
                        box.style.cssText = 'display:block !important;visibility:visible !important;opacity:1 !important;position:fixed !important;left:200px;top:150px;z-index:99999;width:380px;';
                        const inp = box.querySelector('input[type="text"]');
                        if (inp) inp.style.cssText = 'display:block !important;visibility:visible !important;opacity:1 !important;width:280px;height:36px;';
                        const send = [...box.querySelectorAll('div,span')].find(e => e.textContent.trim() === '发送');
                        if (send) send.style.cssText = 'display:block !important;visibility:visible !important;opacity:1 !important;';
                    }"""
                )
                page.wait_for_timeout(800)
                loc2 = page.locator(S.DANMAKU_INPUT_CANDIDATES[0]).first
                if loc2.is_visible(timeout=800):
                    inp = loc2
                    break
            # 面板未挂载:每隔几轮点一次弹幕按钮尝试触发
            elif i % 5 == 4:
                try:
                    page.evaluate(
                        """() => {
                            const els = [...document.querySelectorAll('[data-e2e="player-container"] div')];
                            const btn = els.find(e => (e.className || '').includes(' danmu') || (e.className || '').trim().endsWith('danmu'));
                            if (btn) btn.click();
                        }"""
                    )
                except Exception:
                    pass
        except Exception:
            pass
        page.wait_for_timeout(3000)

    if not inp:
        if log:
            log("   🎬 该视频未开启弹幕功能(网页版),跳过弹幕")
        return False

    if log:
        log(f"   🎈 发送弹幕: {text}")

    # 输入工具:稳定选择器优先,占位符兜底(聚焦后占位符会消失)
    def _find_input(timeout=1200):
        for sel in [
            "div.danmu-setting-box input[type='text']",
            "div.danmakuInputContainer input[type='text']",
            "input[placeholder*='弹幕']",
        ]:
            try:
                loc = page.locator(sel).first
                if loc.is_visible(timeout=timeout):
                    return loc
            except Exception:
                continue
        return None

    # 1) 尝试逐字输入(每字重新定位+聚焦+键盘事件,不会死等 15 秒)
    typed = False
    try:
        for ch in text:
            loc = _find_input(timeout=1200)
            if not loc:
                raise RuntimeError("输入框消失")
            try:
                loc.click(timeout=1000)
            except Exception:
                try:
                    loc.focus(timeout=1000)
                except Exception:
                    pass
            page.keyboard.type(ch)  # 键盘事件发给当前聚焦元素
            page.wait_for_timeout(random.randint(*cfg.get("type_interval_ms", [60, 180])))
        typed = True
    except Exception:
        typed = False

    # 2) 逐字输入失败(输入框被重新渲染):用 JS 直接写入(React 兼容)
    if not typed:
        try:
            ok = page.evaluate(
                """(text) => {
                    const inp = document.querySelector('div.danmu-setting-box input[type="text"]')
                              || document.querySelector('input[placeholder*="弹幕"]');
                    if (!inp) return false;
                    const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
                    setter.call(inp, text);
                    inp.dispatchEvent(new Event('input', { bubbles: true }));
                    return true;
                }""",
                text,
            )
            if not ok:
                if log:
                    log("   🎬 弹幕输入框已消失,跳过")
                return False
            if log:
                log("   (输入框不稳定,已用 JS 直接写入文字)")
        except Exception:
            if log:
                log("   🎬 弹幕输入框已消失,跳过")
            return False

    page.wait_for_timeout(600)

    # 3) 点"发送"按钮。
    # 注意:面板里多个元素 textContent 都是"发送"(最外层容器/输入容器/真按钮),
    # 必须点最内层的真按钮 div.danmakuInputContainer 内的那个。
    def _click_send():
        for sel in [
            "div.danmakuInputContainer div:has-text('发送')",
            "div.danmakuInputContainer > div:has-text('发送')",
        ]:
            try:
                loc = page.locator(sel).last
                if loc.is_visible(timeout=1500):
                    loc.click(timeout=2000)
                    return True
            except Exception:
                continue
        # JS 兜底:点最深层的发送元素
        try:
            return page.evaluate(
                """() => {
                    const box = document.querySelector('div.danmu-setting-box');
                    if (!box) return false;
                    const all = [...box.querySelectorAll('div,span,button')].filter(e => (e.textContent || '').trim() === '发送');
                    const btn = all[all.length - 1]; // 最内层才是真按钮
                    if (btn) { btn.click(); return true; }
                    return false;
                }"""
            )
        except Exception:
            return False

    sent_ok = _click_send()
    if sent_ok:
        if log:
            log("   已点击发送按钮")
    else:
        if log:
            log("   未找到发送按钮,尝试回车")
        try:
            page.keyboard.press("Enter")
        except Exception:
            pass
    page.wait_for_timeout(1800)

    # 4) 如果输入框还有内容,补一个回车;然后验证
    try:
        loc = _find_input(timeout=1200)
        if loc and loc.evaluate("e => e.value"):
            page.keyboard.press("Enter")
            page.wait_for_timeout(1500)
            loc = _find_input(timeout=1200)
        if not loc or not loc.evaluate("e => e.value"):
            if log:
                log("   ✅ 弹幕已发送")
            return True
    except Exception:
        if log:
            log("   ✅ 弹幕已发送(输入框已消失)")
        return True
    if log:
        log("   ❓ 未能确认弹幕是否发出")
    return False
