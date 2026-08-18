# 抖音网页版评论/弹幕助手

基于 Playwright 的抖音网页版自动化工具:按关键词批量搜索视频,去重后自动**点赞**、按模板发送**评论**和**弹幕**,并记录已处理视频,避免重复。

> ⚠️ **风险提示**:本工具仅用于**个人账号日常运营**(每天少量互动)。批量、高频操作违反抖音社区规范,可能导致账号限流甚至封禁,请自行控制频率并承担风险。建议:每天不超过 30 条、两条操作之间间隔 30 秒以上。

## 功能

- ✅ 多关键词依次搜索,自动滚动加载更多结果(关键词在 `config.yaml` 自由增删)
- ✅ 视频去重(数据保存在 `data/processed.json`,不会重复点赞/评论同一视频)
- ✅ **点赞**:给每个处理的视频点赞(已点过的自动跳过)
- ✅ 评论模板随机选取,支持 `{keyword}` 占位符替换,可在 `config.yaml` 自由增删
- ✅ 弹幕发送(仿照评论流程;**仅对开启了弹幕功能的视频生效**,网页版弹幕面板挂载不稳定,发不出去会自动跳过,不影响评论)
- ✅ 真人化输入(随机打字速度、随机思考时间、随机间隔)
- ✅ 登录态持久化(首次扫码,之后免登录)
- ✅ 每日处理上限控制
- ✅ `--dry-run` 试运行模式(只收集不发)
- ✅ 自动检测并等待滑块验证(首次出现时手动拖一次,之后被信任)

## 环境要求

- Windows / macOS / Linux
- Python 3.10+

## 安装

```bash
cd douyin-comment-bot
python -m pip install -r requirements.txt
python -m playwright install chromium
```

## 使用方法

### 1. 修改配置

编辑 `config.yaml`:

| 配置项 | 说明 |
|---|---|
| `keywords` | 要搜索的关键词列表 |
| `max_videos_per_keyword` | 每个关键词最多收集的视频数 |
| `daily_max_videos` | 每天最多处理的视频数 |
| `enable_likes` | 是否给视频点赞(已点过的自动跳过) |
| `enable_comments` | 是否发评论 |
| `comment_templates` | 评论模板(随机选取,`{keyword}` 会被替换) |
| `enable_danmaku` | 是否发弹幕(网页版支持有限) |
| `delay_between_videos` | 两条视频之间随机延迟(秒) |
| `headless` | `false`=显示浏览器窗口(推荐),`true`=后台运行 |
| `proxy` | 浏览器代理,一般留空(直连抖音) |
| `browser_channel` | 浏览器内核,推荐 `chrome`(用电脑上安装的 Chrome,不易被识别为自动化) |

### 2. 试运行(推荐先试一次)

```bash
python main.py --dry-run --keyword 美食
```

只会搜索并打印准备评论的视频,不会真的发送。

### 3. 正式运行

```bash
python main.py
```

**首次运行**:会弹出浏览器窗口,请在窗口里**扫码登录抖音**。登录状态会保存在 `profiles/` 目录,之后不再需要登录。

**滑块验证**:新设备第一次搜索时,抖音会弹出**滑块验证**(黑色半透明遮罩)。请在浏览器窗口里**手动把滑块拖到缺口位置**,拖完页面自动刷新,程序会继续。验证过一次后设备会被信任,之后基本不会再弹。

> 💡 需要安装 Chrome 浏览器(工具默认用真实 Chrome 内核,更不易被风控;没有 Chrome 时把 `config.yaml` 的 `browser_channel` 改为 `""` 即可用内置内核,但更容易触发验证码)。

### 4. 常用命令

```bash
python main.py --keyword 美食 --keyword 旅行     # 只处理指定关键词
python main.py --max 5                          # 临时限制今天最多处理 5 条
python main.py --dry-run                        # 试运行
```

## 目录结构

```
douyin-comment-bot/
├── main.py                 # 主入口
├── config.yaml             # 配置文件
├── requirements.txt
├── douyin_bot/
│   ├── browser.py          # 浏览器管理与登录态
│   ├── searcher.py         # 关键词搜索与视频收集
│   ├── commenter.py        # 评论/弹幕发送
│   ├── selectors.py        # DOM 选择器(改版时在此调整)
│   └── storage.py          # 已处理记录
├── tools/probe.py          # DOM 探测脚本(排查选择器失效时用)
├── profiles/               # 浏览器登录态(自动生成)
└── data/processed.json     # 处理记录(自动生成)
```

## 常见问题

**Q: 找不到评论输入框 / 按钮没反应**
抖音前端经常改版。运行 `python tools/probe.py --video <视频ID>` 探测当前页面结构,然后更新 `douyin_bot/selectors.py` 里的候选选择器。

**Q: 评论发不出去 / 被吞**
大概率被风控或需要手机验证。请降低频率(调大 `delay_between_videos`),确认账号状态正常,或换成人工发。

**Q: 弹幕功能没有生效**
网页版只有视频开启弹幕功能才有弹幕面板,而且抖音网页端的弹幕面板**挂载不稳定**(同一视频有时出现有时不出现,属抖音自身行为)。工具会等待 60 秒尝试(含自动暂停视频防止面板消失),仍不可用则**自动跳过该视频,不影响发评论**。如果确实需要稳定发弹幕,抖音 App 端才支持,需要 App 自动化方案(ADB/Appium)。

**Q: 关键词/评论模板怎么改?**
打开 `config.yaml`,在 `keywords`(一行一个关键词)和 `comment_templates` / `danmaku_templates`(一行一条模板)里自由增删即可,保存后下次运行生效。注意模板里 `{keyword}` 会被替换成当前搜索词。
