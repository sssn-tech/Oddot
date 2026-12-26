# Jarvis 宣传片 · Fable #2（Apple 风格）交付说明

## 成片

| 文件 | 语言 | 时长 | 分辨率 / 帧率 | 视频 | 音频 | 响度（解码实测） |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `jarvis-promo-zh.mp4` | 中文原生 | 35.000 s（2100 帧） | 1920×1080 · 60 fps 逐行 | H.264 yuv420p · Rec.709 tv | AAC 48 kHz 立体声 | −14.5 LUFS · 真峰值 −1.8 dBTP · LRA 4.7 LU |
| `jarvis-promo-en.mp4` | 英文原生 | 35.000 s（2100 帧） | 同上 | 同上 | 同上 | −14.5 LUFS · −1.8 dBTP · LRA 4.7 LU |
| `jarvis-social-15s.mp4` | 中文 | 15.000 s（900 帧） | 同上 | 同上 | 同上 | −14.5 LUFS · −1.8 dBTP · LRA 3.8 LU |
| `jarvis-social-15s-en.mp4` | 英文（补充版） | 15.000 s（900 帧） | 同上 | 同上 | 同上 | −14.5 LUFS · −1.8 dBTP · LRA 3.8 LU |

中英两版各自独立排版、独立渲染，没有同屏双语字幕。没有做竖屏版。

## 创意概念

一句话：**多数 AI 在等你开口，Jarvis 不等。**（收尾：未开口，已着手。 / Before you ask.）

- **开场即论点**：黑底上只有一个真实的 Jarvis 输入框和一根按节拍闪烁的光标（"等待"本身就是画面），
  下一小节整屏只剩一行大字「Jarvis 不等。」，光标跟到句尾后消失。
- **一条线贯穿到底**：同一件待办「制作本周订单看板」从今日清单 → 点纸飞机 → 带着上下文的输入框
  → Work 双栏 → 两个智能体各自算出 1,248 → 两个数字飞到一起重合。全片的证据是一件连着的事，不是功能罗列。
- **Apple 式克制**：纯黑舞台、无发光背景；真实界面元素直接浮在黑底上；一屏只有一处可读文字，
  每行只有一个词用品牌渐变（取自 Prism 的蓝→紫→粉）；硬切全部卡在小节线上，词组按拍进场。
- **结构跟着音乐走**（128 BPM，1 小节 = 1.875 s = 112.5 帧）：

| 时间 | 小节 | 中文 | English | 画面 |
| :--- | :--- | :--- | :--- | :--- |
| 0.00 | 1 | 多数 AI，在等你开口。 | Most AI waits for a prompt. | 空输入框，光标按拍闪 |
| 1.88 | 2 | Jarvis 不等。 | Jarvis doesn’t. | 纯字，渐变扫过关键词 |
| 3.75 | 3–4 | 已经连上你的〔团队/笔记/邮件…〕→ 一整天。 | Connected to your [team/notes/mail…] → whole day. | 12 张真实连接器卡片由慢到快弹入 |
| 7.50 | 5–6 | 你忙你的，它在后台做梦。／人。项目。承诺。都记得。 | It dreams while you work. / People. Projects. Promises. Remembered. | 人物星图从「我」向外一圈圈亮起 |
| 11.25 | 7 | 今天的事，已经排好。 | Your day, already planned. | **Drop**：三条待办逐拍落下 |
| 13.13 | 8 | 连你没记的截止时间，也没漏。 | Even the deadline you never wrote down. | 聊天表格里「今天 17:00 截止」一行被框出，产品原话被划线 |
| 15.00 | 9 | 点一下。 | One tap. | 指针按下纸飞机，镜头穿过按钮 |
| 16.88 | 10 | 上下文，一起带上。 | Context comes with it. | 输入框里已附上任务，按下「交给 Work」 |
| 18.75 | 11 | 智能体，接手。 | Agents take it from here. | Work 双栏，两侧同时往下写 |
| 20.63 | 12 | 一个动手做。／一个独立核对。 | One builds. / One checks. | 左右两段真实对话并排 |
| 22.50 | 13 | 两个智能体，一个答案。 | Two agents. One answer. | 两个 1,248 飞出界面重合 |
| 24.38 | 14 | 是成品，不是草稿。 | Finished. Not a draft. | 纯字，末尾半拍随音乐停顿留黑 |
| 26.25 | 15 | 每晚，陪你回看这一整天。 | At night, it shows you the whole day. | 24 小时活动热力图逐小时点亮（音乐转静） |
| 28.13 | 16 | 你的记忆，只留在这台 Mac。 | Your memory stays on your Mac. | 纯字 |
| 30.00 | 17–18 | Jarvis · 未开口，已着手。 | Jarvis · Before you ask. | 图标丝带由内钩向外展开，转动后静止；最后 1.9 s 完全定格 |

15 秒版用同一套镜头重剪：等待 → 不等 → 排好 → 点一下 → 智能体接手 → 一个答案 → 落版（8 小节整，正好 15.000 s）。

## 真实性与取材

- 全部界面画面来自 `_jarvis_ref/docs/assets/` 的真实截图（chat / tasks / handoff / work / connectors /
  people / review 的中英各一张）。为了能一键重建，这 14 张用到的截图**复制进了 `film/assets/screens/` 并提交**；
  `_jarvis_ref/` 目录本身仍被忽略、未提交。如果不希望这些截图进分支，请告诉我，我改成构建时从 `_jarvis_ref/` 读取。
- 文案中的每个产品事实都出自 README：连接器来源、后台 Dreaming 整理人物/项目/口头承诺、自动识别截止时间
  （画面里划线的是产品自己那句「从往来邮件里自动识别出来（无需手动建提醒）」）、待办一键派给 Work、
  Codex 搭建 + Claude Code 独立核对 1,248、每日复盘、记忆留在本机。
  「多数 AI 在等你开口 / Most AI waits for a prompt」是 README 自己的定位句，属于对比性表述。
- **演绎成分（不是产品真实动效）**：元素的出现顺序和动画是剪辑编排；连接器卡片由截图里的 3×4 重排成 4×3；
  指针、渐变描边框、划线是后期加的；飞出来的大号「1,248」是重新排的字；英文版 Work 截图里的中文日期戳
  （`12月24日 02:11`）被遮掉了 4 处。
- 落版图标不是官方导出的 PNG：`_jarvis_ref/brand/jarvis.png` 实际是一张设置界面截图，所以图标是按
  `brand/Orb.swift`（Prism 几何）和 `brand/MakeIcon.swift`（底板渐变、偏移、描边）在 Skia 里逐参数重建的，
  与封面图上的图标目测一致，但未做像素级比对。
- 连接器卡片里可见第三方产品图标（Gmail、Notion、GitHub 等），属于真实产品界面内容。

## 自检结果

全部基于导出后的成品文件（`film/verify.py` + Cinetic `review.py --web`、`tempo.py`）：

- 4 支成片：时长、解码帧数（2100 / 900）、60 fps 恒定、无不规则时间戳、无重复帧、无局部闪烁标记；
  容器与首个 AVC 头的色彩标记均为 Rec.709（1/1/1，limited range）；音视频流起点对齐（offset 0 ms）。
- 响度见上表，均为编码后解码实测。
- 音乐节拍网格：实测源曲 128.0 BPM，宽带瞬态相对网格偏差约 −2 ms；所有剪辑点和画面切点落在小节线上
  （取整到帧后误差 ≤ 8 ms）。两处音乐接点做了二阶差分检查，未见突跳。
- 音效与画面：把每个音效与编码后的成片做互相关比对（Cinetic `sync_cues`），主片 54 个提示点全部匹配，
  延迟 ≤ 0.4 ms；短片 14 个中 13 个匹配（≤ 1.6 ms），1 个为弱匹配（低鼓声被同拍的音乐盖住，位置仍对齐）。
  单独检查音效本身：滴答/弹出/点击/低鼓的峰值距画面接触 ≤ 2 ms，「气息」和「呼啸」两种渐起音效的峰值晚 13–20 ms（约 1 帧，有意为之）。
  注意：`review.py` 的"最近峰值"一栏在主片里对 15 个提示点报出 2–4 帧偏差，那是因为那些位置上最响的峰值是音乐鼓点而不是音效，
  不代表音效错位；但这也说明 drop 段里 −15 dB 的细小音效很可能被音乐盖住，是否听得见需要人耳确认。
- 落版：主片最后 1.9 s、短片最后约 1.4 s 画面逐帧不变（为避免静止段被强制关键帧"呼吸"，改用长 GOP 编码）。
- 节奏复查（`tempo.py`）标出的三段低变化区：第 2 小节纯字、第 15 小节热力图、落版。前两段是有意的"留白拍"，
  第一轮里另外两段真正偏平的段落已改掉（逐拍出字 + 渐变扫过；把"建/核对"两个单独特写合并成并排双栏；
  新增「交给 Work」这一步）。

### 我没能做到、需要你知道的

- **我听不到声音，也无法以正常速度观看成片。** 选曲依据的是曲库标签和对波形的数值分析（速度、段落能量、
  鼓点位置），混音和音效电平是按数值设定的保守值，没有经过人耳试听；Cinetic 建议的"两首候选曲对同一画面 A/B 试听"
  也没有做。画面是通过逐帧导出和联系表检查的。**请务必带声音完整看一遍**，尤其是：drop（11.25 s）的冲击感、
  音效是否过响或过弱、26.25 s 处音乐由满转静的衔接。
- 特写镜头里的界面是截图放大（最大约 1.4 倍），文字略软于原生渲染；没有可用的更高分辨率素材。
- 主片 35 s，比 Cinetic 对发布片建议的 22–32 s 略长。

## 第三方素材署名

- **音乐**："Arena" by KV（https://www.youtube.com/c/KVmusicprod），Royalty Free Music by
  https://www.free-stock-music.com ，来源页 https://www.free-stock-music.com/kv-arena.html ，
  许可 **CC BY 4.0**（https://creativecommons.org/licenses/by/4.0/）。已剪辑重排、淡出并与音效混合。
  **公开发布时必须在视频说明里附上这条署名**（详见 `film/audio/CREDITS.md`）。许可条款是我在 2026-12-26 从来源页读到的，
  发布前请再确认一次。
- **音效**：全部由 `film/audio.py` 用噪声和正弦扫频合成，无第三方采样。
- **字体**：Inter 4.1（SIL OFL 1.1）、Noto Sans SC 可变字重（SIL OFL 1.1），许可文本在 `film/fonts/`。

## 一键重跑

```sh
./film/build.sh
```

约 4 分钟（5 核 CPU）重建全部 4 支成片并打印实测参数。依赖：已安装的 Cinetic Studio 技能
（`~/.claude/skills/cinetic-studio/scripts` 的 `stage.py` / `lettering.py`，可用 `CINETIC_SCRIPTS` 覆盖）、
其 Python 环境（`~/.local/share/cinetic-studio/.venv/bin/python`，可用 `PY` 覆盖）和 `ffmpeg`。

单支重建或导出静帧：

```sh
cd film
$PY film.py  --cut main --lang zh --out work/zh.picture.mp4
$PY audio.py --cut main --picture work/zh.picture.mp4 --out ../deliverables/jarvis-promo-zh.mp4
$PY sheet.py --cut social --lang en --frames 60 300 700 --out work/sheet.png   # 联系表
```

源码结构（`film/`）：`copy_deck.py` 中英文案 · `scenes_a/b/c.py` 分镜 · `core.py` 排版、截图合成与 Prism 图标 ·
`film.py` 时间线与画面渲染 · `audio.py` 配乐剪辑、音效合成与混音 · `verify.py` 成片实测 · `build.sh` 总入口。
