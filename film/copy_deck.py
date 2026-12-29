"""The copy deck of 《奇点前夜》, the Chinese film. Headline groups are (text, beat) pairs: the beat
inside the scene on which that group arrives; an optional third item tints the group.
The f_* and t_* entries are staged example content: one made-up project, a mobile redesign
with a review on Thursday at 10:30.
"""
from core import SEAL

ZH = dict(
    code="zh",
    k=0.93,                      # headline size factor
    brand="奇异点",
    # ---- the eight sources: name, medium, the fact the product takes from it
    src=dict(
        wechat=("微信", "图片 · 白板草图", "白板新草图"),
        wecom=("企业微信", "视频 · 旧版录屏", "旧版交互录屏"),
        feishu=("飞书", "群聊 · 催办", "催办：周四前要 Demo"),
        zoom=("Zoom", "语音 · 会议原声", "原声：对旧版没底"),
        calendar=("日历", "日程 · 评审", "周四 10:30 评审"),
        github=("GitHub", "代码 · PR", "PR #57 首页改版"),
        notion=("Notion", "笔记 · 要点", "要点：步骤 5 → 3"),
        gmail=("Gmail", "表格 · 附件", "旧版埋点数据.csv"),
    ),
    f_img=("林澈", "林", "白板拍了一张，新首页想这么改"), f_img_note="结果先给", f_img_badge="图片",
    f_wb_title="新首页", f_wb_old="5步", f_wb_new="3步", f_wb_ghost="周四评审",
    f_vid_label="录屏", f_vid_cap="旧版操作录屏 · 02:18",
    f_size=44,
    f_chat=[("唐悦", "唐", "改版 Demo，周四评审前能出吗？"),
            ("陈默", "陈", "先按旧版改吧，稳一点。"),
            ("唐悦", "唐", "周四 10:30，别迟。")],
    f_people=["唐", "陈", "林"],
    f_days=["周一", "周二", "周三", "周四", "周五"],
    f_event="改版评审", f_event_size=30,
    f_pr_title="feat: 首页改版 #57",
    f_note_title="改版要点",
    f_note=["首屏先给结果", "步骤 5 → 3", "旧版数据别丢"], f_note_size=40,
    f_mail_ini="数", f_mail_from="数据组", f_mail_subject="旧版埋点数据",
    f_mail_body="原始明细见附件，未做清洗。", f_mail_file="funnel_v1.csv",
    # ---- act one
    pile_a=[("一个项目。", 0), ("八处碎片。", 0.5)],
    pile_b=[("靠人，", 0), ("拼不起来。", 0.5)],
    # ---- act two: the transcript against the raw recording
    t_title="周三 · 评审预备会", t_kind="会议转写",
    t_rows=[("唐悦", "唐", "00:12:31", "那首页到底按哪版走？"),
            ("陈默", "陈", "00:12:42", "行吧，那就按旧方案走吧。"),
            ("唐悦", "唐", "00:12:49", "好，那就这么定。")],
    t_verdict="字面结论 · 达成一致",
    t_head=[("看转写，", 0), ("是同意。", 1)],
    listen=[("听原声，", 4), ("是另一回事。", 5)],
    t_cut=3,                     # the sentence parts where the speaker stopped: 行吧，| 那就…
    reading="直读原声", listening="聆听中", raw="原声",
    pause="停顿 {} 秒", tone="语调 · 勉强、迟疑", whiteboard="白板上 · 另有新设计",
    truth=[("嘴上妥协，", 0), ("其实没底。", 0.5, SEAL)],
    unresolved="新旧方案 · 分歧未决",
    thesis_a=[("不只转文字。", 0)],
    thesis_b=[("读懂原模态，", 0), ("才是真正的懂。", 0.75)],
    # ---- act three: one context, one question
    gather=[("未开口，", 0), ("先理清。", 0.5)],
    project="移动端改版", context="项目脉络 · 8 处来源", review="周四 10:30 评审", left="距评审",
    conflict="分歧未决", conflict_a="旧版方案", conflict_b="白板新设计",
    ask_a="原声里，听出了犹豫——", ask_hot="听出了犹豫",
    ask_b="所以，要不要做两版？",
    task="改版 Demo：A 旧版稳妥改 ｜ B 白板新设计",
    scope="做两版", scope_tag="默认",
    scope_opts=[("做两版", "A、B 并行，评审时对比"), ("做 A", "旧版稳妥改"), ("做 B", "白板新设计")],
    task_due="周四 10:30 前", task_to="交给 Work · 4 个智能体", evidence="依据 · 8 处来源",
    # ---- act four and five: Work
    carry=[("全部上下文，", 0), ("一起带走。", 0.5)],
    nav=["奇异点", "记忆", "连接器", "Work"], recent="最近对话", chat_a="移动端改版 · 双 Demo",
    chat_b="评审预备会 · 原声", account=("林", "林澈", "账户设置"), search="搜索",
    group="移动端改版 · 协作组", board="公告板", record="执行记录",
    steps=["方案争辩", "交叉评审", "并行编码", "自动测试", "独立验收"],
    st_done="已完成", st_run="执行中", st_wait="等待",
    sent="由奇异点派发", brief="两套都做，周四 10:30 前交付",
    host_local="林澈的 MacBook Pro", host_remote="私有云 · home-lab",
    say=dict(codex=("方案 A", "旧版稳妥改，风险最小"), claude=("方案 B", "照白板重排，结果先给"),
             gemini=("同一组测试", "两套都要过 12 项"), deepseek=("先对齐接口", "再分两路并行")),
    review_title="交叉评审", review_note="四份方案互审 · 无阻塞项", review_n="{} / 4 通过",
    lane_a="Demo A · 旧版稳妥改", lane_b="Demo B · 白板新设计", building="构建中",
    tests="自动测试", tests_n="{} / 12", passed="12 项全部通过",
    accept="独立验收", accept_a="Demo A 验收通过", accept_b="Demo B 验收通过",
    accept_by="由未参与构建的智能体复核", ready="两套 Demo · 交付就绪",
    eve="周三 23:47", night_day="周四",
    # ---- act five: the lid and the private cloud
    cloud="个人私有云", cloud_sub="SSH · home-lab", cloud_keep="数据留在你的服务器",
    lid_a=[("合盖走人，", 0), ("不断联。", 0.5)],
    lid_b=[("私域主权，", 0), ("不出界。", 0.5)],
    # ---- act six: two demos, one call
    dawn="周四 06:00", dawn_sub="评审前 4.5 小时",
    said="两套 Demo 都跑通了，等你拍板。",
    demo_head=[("两套成品，", 0), ("等你一眼拍板。", 0.5)],
    demo_a="Demo A", demo_a_sub="旧版稳妥改", demo_b="Demo B", demo_b_sub="白板新设计",
    m_steps="步骤", a_steps="5 → 4", b_steps="5 → 3", m_tests="测试 6 / 6", m_ok="已验收", open="打开",
    m_time="完成用时", m_sec="{} 秒", a_time=42, b_time=26,
    choose="选这版", chosen="已拍板",
    title="《奇点前夜》", coming="即将降临",
)

DECKS = {"zh": ZH}
