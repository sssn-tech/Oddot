"""Native copy decks. Each language is written on its own, not translated line by line.

Groups are (text, beat) pairs: the beat (inside the scene) on which that word group arrives.
"""

EN = dict(
    code="en",
    k=1.0,  # headline size factor
    hook_a=[("Most AI ", 0), ("waits ", 1), ("for a prompt.", 2)],
    hook_a_short=[("Most AI ", 0), ("waits.", 1)],
    hook_b=[("Jarvis ", 0), ("doesn’t.", 1)],
    conn_prefix="Connected to your ",
    conn_words=["team", "notes", "mail", "calendar", "code", "recordings", "chats", "messages",
                "browsing", "posts", "schedule", "meetings"],
    conn_final="whole day.",
    dream_a=[("It ", 0), ("dreams ", 0), ("while you work.", 1)],
    dream_b=[("People. ", 4), ("Projects. ", 4.5), ("Promises. ", 5), ("Remembered.", 5.5)],
    todos=[("Your day, ", 0), ("already planned.", 0)],
    deadline=[("Even the deadline ", 0), ("you never wrote down.", 1)],
    tap=[("One tap.", 0)],
    work=[("Agents ", 0), ("take it from here.", 0)],
    handoff=[("Context ", 0), ("comes with it.", 1)],
    build="One builds.",
    check="One checks.",
    match=[("Two agents. ", 0), ("One answer.", 2)],
    match_sub="Verified · 0 mismatches",
    finished=[("Finished. ", 0), ("Not a draft.", 1)],
    review=[("At night, ", 0), ("it shows you the whole day.", 1)],
    private=[("Your memory ", 4), ("stays on your Mac.", 5)],
    tagline="Before you ask.",
)

ZH = dict(
    code="zh",
    k=0.93,
    hook_a=[("多数 AI，", 0), ("在等", 1), ("你开口。", 2)],
    hook_a_short=[("多数 AI，", 0), ("在等你开口。", 1)],
    hook_b=[("Jarvis ", 0), ("不等。", 1)],
    conn_prefix="已经连上你的",
    conn_words=["团队", "笔记", "邮件", "日历", "代码", "录音", "聊天", "信息",
                "浏览", "帖子", "排期", "会议"],
    conn_final="一整天。",
    dream_a=[("你忙你的，", 0), ("它在后台", 1), ("做梦。", 1)],
    dream_b=[("人。", 4), ("项目。", 4.5), ("承诺。", 5), ("都记得。", 5.5)],
    todos=[("今天的事，", 0), ("已经排好。", 0)],
    deadline=[("连你没记的截止时间，", 0), ("也没漏。", 1)],
    tap=[("点一下。", 0)],
    work=[("智能体，", 0), ("接手。", 0)],
    handoff=[("上下文，", 0), ("一起带上。", 1)],
    build="一个动手做。",
    check="一个独立核对。",
    match=[("两个智能体，", 0), ("一个答案。", 2)],
    match_sub="校验通过 · 0 处差异",
    finished=[("是成品，", 0), ("不是草稿。", 1)],
    review=[("每晚，", 0), ("陪你回看这一整天。", 1)],
    private=[("你的记忆，", 4), ("只留在这台 Mac。", 5)],
    tagline="未开口，已着手。",
)

DECKS = {"en": EN, "zh": ZH}
