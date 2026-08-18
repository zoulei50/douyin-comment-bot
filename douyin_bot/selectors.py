"""抖音网页版 DOM 选择器集中管理(已按 2026-08 实测校准)。

抖音前端改版频繁,这里只保留相对稳定的结构性选择器。
如果某个选择器失效,工具会打印提示,按提示修改这里即可。
"""

# 评论面板入口:视频下方评论区图标,点击展开评论面板
COMMENT_PANEL_OPEN = [
    "div[data-e2e='feed-comment-icon']",
    "[data-e2e*='comment-icon']",
]

# 评论输入触发区:点它才激活 Draft 编辑器(提示文字"留下你的精彩评论吧")
COMMENT_INPUT_TRIGGER = [
    "div.comment-input-inner-container",
    "[class*='comment-input-inner']",
]

# 评论输入框:激活后的 Draft.js 编辑器
#   <div contenteditable="true" class="notranslate public-DraftEditor-content">
COMMENT_INPUT_CANDIDATES = [
    "div.public-DraftEditor-content[contenteditable='true']",
    "[contenteditable='true'].notranslate",
    "[data-e2e='comment-list'] [contenteditable='true']",
    "textarea[placeholder*='友善']",
    "textarea[placeholder*='评论']",
    "textarea",
]

# 评论发布按钮:输入内容后才出现。
# 注意:页面上有干扰项 data-e2e='detail-video-publish-time'(发布时间),
# 必须限定在评论输入区范围内查找,并排除 detail-video-* 前缀。
COMMENT_SUBMIT_CANDIDATES = [
    "div.comment-input-inner-container span:has-text('发布')",
    "div.comment-input-inner-container div:has-text('发布')",
    "[class*='comment-post']",
    "[class*='publish-comment']",
    "span:has-text('发送')",
    "button:has-text('发布')",
    "span:has-text('发布')",
]

# 弹幕设置面板(含开关/列表/输入框/发送按钮),视频开启弹幕时自动挂载
DANMAKU_PANEL = "div.danmu-setting-box"

# 弹幕输入框:在弹幕设置面板里,注意要选 type=text(面板里还有开关 checkbox)
DANMAKU_INPUT_CANDIDATES = [
    "div.danmu-setting-box input[type='text']",
    "div.danmu-setting-box input[placeholder*='弹幕']",
    "input[placeholder*='弹幕']",
    "div.danmakuInputContainer input",
]

# 弹幕容器(用于判断视频是否开启弹幕)
DANMAKU_CONTAINER = "div[data-e2e='danmaku-container']"

# 播放器容器
PLAYER_CONTAINER = "div[data-e2e='player-container']"

# 评论列表
COMMENT_LIST = "div[data-e2e='comment-list']"

# 点赞按钮:data-e2e-state 区分状态(no-digged=未赞 / is-digged=已赞)
LIKE_BUTTON = "div[data-e2e='video-player-digg']"

# 登录弹窗关闭按钮
LOGIN_CLOSE_CANDIDATES = [
    "svg[data-e2e*='login-close']",
    "[data-e2e='login-close']",
    "div[class*='close'] svg",
]

# 已登录的判定:页面右上角头像
AVATAR_CANDIDATES = [
    "img[data-e2e*='avatar']",
    "[data-e2e*='user-avatar']",
    "span[data-e2e='live-avatar']",
    "a[href*='/user/'] img",
]
