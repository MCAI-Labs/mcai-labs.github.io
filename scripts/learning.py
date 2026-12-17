"""Compile the learning map from actual published lessons before indexing."""
from datetime import date
from html import escape
import json
from urllib.parse import urlsplit
from reading import lesson_order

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


def compile_learning(root, pages):
    lessons = sorted([p for p in pages if pages[p].snapshot], key=lesson_order)
    latest, roadmap, experiments, catalog = [], [], [], {}
    for p in lessons:
        meta = pages[p].meta
        code = p.parent.name
        url = urlsplit(meta["og:url"]).path
        track = pages[p.parent.parent / "index.html"].meta["og:title"].split(" | ")[0]
        title = meta["citation_title"]
        catalog[code] = dict(url=url, title=title, track=track)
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
        roadmap.append(f"""<section class="bench node"><small>{code.upper()}　/　{escape(track)}</small>
            <h2><a href="{url}">{escape(title)} →</a></h2><p>{requirement}</p>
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
    route = root / "roadmap/index.html"
    route.write_text(route.read_text().replace("<!-- roadmap -->",
        '<div class="route">' + "".join(roadmap) + '</div><a class="feature" href="/smart-display/">智慧屏专题 →　下一步 · 上板验证（规划中）</a><a class="crumb" href="https://github.com/MCAI-Labs/roadmap">GitHub 完整计划 ↗</a>'))
