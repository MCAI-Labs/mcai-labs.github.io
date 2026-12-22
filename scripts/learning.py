"""Compile the learning map from actual published lessons before indexing."""
from datetime import date
from html import escape
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
from reading import lesson_order

PLAN = "https://github.com/MCAI-Labs/roadmap/blob/main/series/content-roadmap.md"
TRACKS = {
    "ai-coding": ("AI", "ai-编程实战", "可以从 03 · 项目上下文的 AI-001 开始。后续从理解仓库、写验收任务到复验实验，按课号衔接。"),
    "rust-course": ("RS", "rust-课堂", "RS-001 属于 01 · 安装、Cargo 与第一个程序。从算一帧的字节数开始，逐步增加行间隔、格式及命令行参数。"),
    "embedded-rust": ("ER", "rust-嵌入式", "ER-001 和 ER-002 都在 09 · 图形与刷新，建议先做分批刷屏与局部更新，再看模拟总线和验收报告。"),
    "open-source-lab": ("OS", "开源工坊", "源码按项目及工程主题分组，OS 课号在整个栏目内连续编号。OS-001 在 MoteMQ 分组，OS-000 是单列的创刊篇。"),
}

# First public lesson commits, not WeChat publication dates.
COURSES = {
    "ai-001": ("2026-12-17", "AGENTS.md 自检", "入门", "准备一份项目约定"),
    "rs-001": ("2026-12-17", "帧缓冲计算器", "入门", "了解像素与字节"),
    "er-001": ("2026-12-17", "智慧屏刷屏模拟器", "进阶", "先学 RS-001"),
    "os-001": ("2026-12-17", "MQTT Topic 校验器", "进阶", "能读 Rust 函数与测试"),
}
PROJECTS = [
    ("moteframe", "MoteFrame", "设备框架", "渲染 → 暂存区 → 屏幕", "er-001"),
    ("motemq", "MoteMQ", "消息服务", "发布报文 → 协议解析 → 主题校验", "os-001"),
    ("wearbase", "WearBase", "穿戴运营", "多应用 → Rust 服务 → 业务模块", "ai-001"),
    ("gitflow-cli", "gitflow-cli", "研发工具", "命令行 → 平台适配 → 代码托管", "ai-001"),
]


def chapter_rows(repo):
    """Read the chapter table from the same snapshot as the lesson sources."""
    lines = (Path("sources") / repo / "README.md").read_text(encoding="utf-8").splitlines()
    header = next((i for i, line in enumerate(lines) if line.rstrip().endswith("| 已上线课时 | 计划课时 |")), None)
    if header is None:
        raise ValueError(f"{repo}: missing chapter and lesson table")
    for line in lines[header + 2:]:
        if not line.startswith("|"):
            break
        cells = re.split(r"(?<!\\)\|", line.strip().strip("|"))
        chapter, _, _, plans = [cell.strip().replace(r"\|", "|") for cell in cells]
        match = re.fullmatch(r"\[([^\]]+)\]\((?:\./)?([\w/-]+)/\)", chapter)
        if match is None:
            raise ValueError(f"{repo}: invalid chapter link {chapter!r}")
        label, directory = match.groups()
        yield label, directory, [item.strip() for item in plans.split("<br>") if item.strip() not in ("", "暂无", "—")]


def first_batch_count(lessons, prefix):
    return sum(f"{prefix.lower()}-{number:03}" in lessons for number in range(1, 11))


def chapter_guide(repo, lessons, chapters):
    prefix, anchor, example = TRACKS[repo]
    plan = f"{PLAN}#{anchor}"
    explanation = (
        f"章节前的数字（如 01、02、03）对应源码的主题目录。{prefix}-001 这类课号标识本栏的一篇教程。"
        if repo != "open-source-lab" else ""
    )
    published = {}
    for code, lesson in lessons.items():
        source = urlsplit(lesson["source"]).path.split("/", 5)[5]
        directory = source.rstrip("/").rsplit("/", 1)[0]
        published.setdefault(directory, []).append((code, lesson))
    rows = []
    for label, directory, plans in chapters:
        chapter = f"https://github.com/MCAI-Labs/{repo}/tree/main/{directory}/"
        live = [
            f'<li><a href="{lesson["url"]}">{code.upper()} · {escape(lesson["title"])}</a></li>'
            for code, lesson in published.get(directory, [])
        ]
        future = [
            f"<li>{escape(item)}</li>" for item in plans
            if item.partition(" · ")[0].lower() not in lessons
        ]
        live_html = ''.join(live) or '<li>暂无</li>'
        future_html = ''.join(future) or f'<li><a href="{plan}">见栏目路线图 ↗</a></li>'
        rows.append(f"""<li class="chapter">
            <h3><a href="{chapter}">{escape(label)} ↗</a></h3>
            <dl class="chapter-lessons">
              <div><dt>已上线</dt><dd><ul>{live_html}</ul></dd></div>
              <div><dt>计划课时</dt><dd><ul>{future_html}</ul></dd></div>
            </dl>
          </li>""")
    return f"""<section class="chapter-guide" aria-labelledby="guide-title">
      <h2 id="guide-title">章节与课时</h2>
      <p>{explanation}{example}</p>
      <p><strong>首批课时 · {first_batch_count(lessons, prefix)}/10 篇已上线</strong></p>
      <p><a href="{plan}">查看本栏课时规划、前置课和实验依据 ↗</a> · <a href="/roadmap/">网站学习路线</a></p>
      <ul class="chapter-list">{''.join(rows)}</ul>
    </section>"""


def compile_learning(root, pages):
    lessons = sorted([p for p in pages if pages[p].snapshot], key=lesson_order)
    latest, experiments, catalog = [], [], {}
    tracks = {repo: {} for repo in TRACKS}
    roadmap = {repo: [] for repo in TRACKS}
    for p in lessons:
        meta = pages[p].meta
        code = p.parent.name
        url = urlsplit(meta["og:url"]).path
        track = pages[p.parent.parent / "index.html"].meta["og:title"].split(" | ")[0]
        title = meta["citation_title"]
        catalog[code] = dict(url=url, title=title, track=track)
        repo = p.parent.parent.name
        tracks[repo][code] = dict(url=url, title=title, source=pages[p].snapshot)
        day, lab, level, start = COURSES.get(code, ("", "", "", ""))
        day = meta.get("article:published_time", day)
        if day:
            day = date.fromisoformat(day).isoformat()
            meta["article:published_time"] = day
        link = f'<a href="/labs/#{code}">做实验 →</a>' if lab else ""
        p.write_text(p.read_text().replace("<!-- lab-link -->", link))
        if lab:
            experiments.append(f'<a class="tile" href="/labs/#{code}"><small>{code.upper()}</small><strong>{lab} →</strong></a>')
        latest.append((day, f'<a class="lesson" href="{url}"><b>{code.upper()}</b><strong>{escape(title)}</strong><span>{day or escape(track)}</span>→</a>'))
        requirement = f'{level} · 无需硬件 · {start}' if level else escape(track)
        roadmap[repo].append(f"""<section class="bench node"><small>{code.upper()}</small>
            <h4><a href="{url}">{escape(title)} →</a></h4><p>{requirement}</p>
            <div class="tools"><button data-done="{code}">标记完成</button>{link}
            <a href="{escape(pages[p].snapshot)}">配套源码 ↗</a></div></section>""")
    (root / "lessons.json").write_text(json.dumps(catalog, ensure_ascii=False))
    cards = []
    stats = json.loads((root / "projects.json").read_text())
    projects = root / "projects/index.html"
    content = projects.read_text()
    for repo, title, label, flow, code in PROJECTS:
        stars, forks, pushed = stats[repo]
        base = f"https://github.com/byx-darwin/{repo}"
        cards.append(f'<a class="tile" href="/projects/#{repo}-stats"><small>{label}</small><strong>{title} ↗</strong></a>')
        detail = f"""<section class="project" id="{repo}-stats"><div class="flow">{flow}</div>
            <p>★ {stars} Stars　⑂ {forks} Forks　最近推送 {date.fromisoformat(pushed)}</p>
            <div class="tools"><a href="{base}">源码与快速开始 ↗</a><a href="{base}/commits">提交记录</a>
            <a href="{catalog[code]['url']}">{code.upper()}</a><a href="/labs/#{code}">{COURSES[code][1]}</a></div></section>"""
        marker = title + " · "
        pos = content.index("</h2>", content.index(marker)) + 5
        content = content[:pos] + detail + content[pos:]
    projects.write_text(content)
    home = root / "index.html"
    html = home.read_text().replace("<!-- latest -->", "".join(x for _, x in sorted(latest, key=lambda pair: pair[0], reverse=True)[:6]))
    for name, items in [("experiments", experiments), ("projects", cards)]:
        html = html.replace(f"<!-- {name} -->", '<div class="cards">' + "".join(items) + "</div>")
    home.write_text(html)
    groups = []
    first_batch_total = 0
    for repo, (prefix, anchor, _) in TRACKS.items():
        section = root / repo / "index.html"
        chapters = list(chapter_rows(repo))
        section.write_text(section.read_text().replace("<!-- chapter-guide -->", chapter_guide(repo, tracks[repo], chapters)))
        title = pages[section].meta["og:title"].removesuffix(" | 沐宸AI")
        planned = sorted({
            code for _, _, plans in chapters for item in plans
            if re.fullmatch(rf"{prefix}-\d{{3}}", code := item.partition(" · ")[0])
            and code.lower() not in tracks[repo]
        })
        preview = "、".join(planned[:3]) + (" 等" if len(planned) > 3 else "")
        plan_label = f"计划课时 · {preview}" if preview else "计划课时"
        current_count = first_batch_count(tracks[repo], prefix)
        first_batch_total += current_count
        groups.append(f"""<section class="route-track" id="{repo}" aria-labelledby="{repo}-title">
          <h3 id="{repo}-title">{escape(title)}</h3>
          <p>首批 {current_count}/10 篇已上线</p>
          <div class="route">{''.join(roadmap[repo])}</div>
          <p><a href="/{repo}/#guide-title">章节与课时</a> · <a href="{PLAN}#{anchor}">{plan_label} ↗</a></p>
        </section>""")
    route = root / "roadmap/index.html"
    route.write_text(route.read_text().replace("<!-- roadmap -->", f"""
      <p class="route-intro">源码里的 01、02、03 是主题目录编号。AI、RS、ER、OS 开头的课号对应各栏目的独立教程，开源工坊的源码按项目和主题分组。可以直接开始下面已上线的课，各栏的计划入口列出待写课时。</p>
      <h2 id="route-start">已上线教程</h2>
      <p><strong>首批进度 · {first_batch_total}/40 篇已上线</strong></p>
      {''.join(groups)}
      <section class="route-next" aria-labelledby="route-next">
        <h2 id="route-next">后续规划</h2>
        <p><a href="{PLAN}">首批 40 篇课时明细 ↗</a> · <a href="{PLAN}#其余-360-篇的阶段目标">后续 360 篇阶段目标 ↗</a></p>
        <a class="feature" href="/smart-display/">智慧屏专题 →　下一步 · 上板验证（规划中）</a>
        <p><a class="crumb" href="https://github.com/MCAI-Labs/roadmap">GitHub 完整计划 ↗</a></p>
      </section>"""))
