"""Generate the static site from the student guides and audited workspace exporter."""

import argparse
import re
import shutil
import subprocess
import tempfile
import zipfile
from dataclasses import dataclass
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt
from markdown_it.token import Token

ROOT = Path(__file__).resolve().parents[1]
ASSETS = Path(__file__).parent / "assets"
PAGES = (
    "syllabus",
    "prerequisites",
    "grading-rubric",
    "teaching-guide",
    "common-mistakes",
    "transfer",
)
LEVELS = ("入門", "進階", "綜合挑戰")
TASK = re.compile(r"(?:Task|Milestone) (\d) · (.+)（(\d+) 分鐘）")
MD = MarkdownIt("commonmark", {"html": False}).enable("table")
ICONS = {
    "arrow": "M4 12h16m-7-7 7 7-7 7",
    "back": "M20 12H4m7-7-7 7 7 7",
    "clock": "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 7v5l3 2",
    "stack": "m2 7 10-5 10 5-10 5L2 7Zm0 5 10 5 10-5M2 17l10 5 10-5",
    "terminal": "M3 4h18v16H3zM7 9l3 3-3 3m6 0h4",
    "download": "M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5",
    "book": "M12 6Q8 3 2 5v14q6-2 10 1 4-3 10-1V5q-6-2-10 1v14",
    "right": "m9 5 7 7-7 7",
}


def icon(name: str) -> str:
    return (
        f'<svg viewBox="0 0 24 24" class="icon" aria-hidden="true"><path d="{ICONS[name]}"/></svg>'
    )


@dataclass(frozen=True)
class Lab:
    number: int
    title: str
    subtitle: str
    guide: str
    worksheet: str
    minutes: int

    @property
    def slug(self) -> str:
        return f"lab{self.number}"


def read_labs() -> list[Lab]:
    labs = []
    for number, path in enumerate(sorted((ROOT / "labs").glob("lab*")), 1):
        guide = (path / "README.md").read_text()
        heading, intro, body = guide.split("\n\n", 2)
        prefix = f"# Lab {number} · "
        if not heading.startswith(prefix) or not intro.startswith("> "):
            raise ValueError(f"{path}: expected lab heading and subtitle")
        tokens = MD.parse(body)
        headings = [
            (token.tag, tokens[i + 1].content)
            for i, token in enumerate(tokens)
            if token.type == "heading_open" and token.level == 0
        ]
        sections = "學習目標 先備條件 背景 任務 實驗 概念題 驗收測試 交付成果 參考資料".split()
        if [text for tag, text in headings if tag == "h2"] != sections:
            raise ValueError(f"{path}: missing or out-of-order section heading")
        tasks = [
            match.groups()
            for tag, text in headings[4:10]
            if tag == "h3" and (match := TASK.fullmatch(text))
        ]
        if len(headings) != 15 or [n for n, _, _ in tasks] != list("123456"):
            raise ValueError(f"{path}: expected six sequential task headings under 任務")
        labs.append(
            Lab(
                number,
                heading[len(prefix) :],
                intro[2:],
                body,
                (path / "worksheet.md").read_text(),
                sum(int(t[2]) for t in tasks),
            )
        )
    if len(labs) != 3:
        raise ValueError("Expected exactly three lab guides")
    return labs


def render(source: str, *, lab: Lab | None = None, toc: list[str] | None = None) -> str:
    """Render Markdown with raw HTML disabled, assigning stable section and task anchors."""
    tokens = MD.parse(source)
    output = []
    section = 0
    for i, token in enumerate(tokens):
        if token.type == "heading_open" and token.tag != "h1":
            title = tokens[i + 1].content
            task = TASK.fullmatch(title) if lab else None
            if task:
                number, label, minutes = task.groups()
                anchor = "task-" + number
                title = label
                token.attrSet("class", "task")
                output.append(
                    Token(
                        "html_block",
                        "",
                        0,
                        content=(
                            f'<label class="task-check enhanced"><input type="checkbox" data-task="{lab.slug}-{number}">'
                            f"<span>完成第 {number} 項</span></label>"
                        ),
                    )
                )
                tokens[i + 1].children = [
                    Token(
                        "html_inline",
                        "",
                        0,
                        content=(
                            f"<small>{'Milestone' if lab.number == 3 else 'Task'} {number} · {minutes} 分鐘</small>{escape(label)}"
                        ),
                    )
                ]
            else:
                section += 1
                anchor = f"section-{section}"
            token.attrSet("id", anchor)
            if toc is not None:
                style = f'class="step" data-for="{lab.slug}-{number}"' if task else ""
                toc.append(f'<a {style} href="#{anchor}">{escape(title)}</a>')
        if token.type == "table_open":
            output.append(Token("html_block", "", 0, content='<div class="table" tabindex="0">'))
        output.append(token)
        if token.type == "table_close":
            output.append(Token("html_block", "", 0, content="</div>"))
    return MD.renderer.render(output, MD.options, {})


def page(title: str, content: str, active: str = "index") -> str:
    links = [("index", "課程總覽"), ("syllabus", "課程大綱"), ("resources", "學習資源")]
    navigation = "".join(
        f'<a href="{key}.html"' + (' aria-current="page"' if key == active else "") + f">{name}</a>"
        for key, name in links
    )
    return f"""<!doctype html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} · LearnDocker</title>
<link rel="icon" href="assets/logo.svg">
<link rel="stylesheet" href="assets/style.css">
<script defer src="assets/progress.js"></script>
</head>
<body>
<a class="skip" href="#main">跳到主要內容</a>
<header><div class="wrap nav">
  <a class="brand" href="index.html"><img src="assets/logo.svg" width="38" height="38" alt="">LearnDocker</a>
  <nav aria-label="主導覽">{navigation}</nav>
  <a class="progress enhanced" href="index.html#labs"><i aria-hidden="true"></i>學習進度 <b data-count>0 / 18</b></a>
</div></header>
<p data-notice role="status" hidden></p>
<main id="main">{content}</main>
<footer class="wrap"><span>LearnDocker</span><a href="prerequisites.html">環境檢查</a>
<a href="grading-rubric.html">評分規準</a><a href="resources.html">教材下載</a></footer>
</body></html>"""


def home(labs: list[Lab]) -> str:
    cards = []
    for lab, level in zip(labs, LEVELS, strict=True):
        subject, subtitle = lab.subtitle.split("：")
        cards.append(f"""<a class="lab-link" data-lab="{lab.slug}" href="{lab.slug}.html">
<div class="art"><span>Lab 0{lab.number}</span><img src="assets/{lab.slug}.svg" alt=""></div>
<div class="info">
<div class="meta">{level}<span></span>{icon("clock")}{lab.minutes} 分鐘</div>
<h3>{escape(subject)}{icon("arrow")}</h3>
<p>{escape(subtitle)}</p>
<div class="meter enhanced"><progress max="6" value="0" aria-label="Lab {lab.number} 進度"></progress><b>0 / 6</b></div>
</div></a>""")
    return page(
        "Docker & Docker Compose",
        f"""
<div class="hero"><div class="wrap mast">
<div class="lead">
<div class="facts">{icon("stack")}3 個實作 Lab <span></span>{icon("clock")}8 小時</div>
<h1>Docker &amp;<br>Docker Compose</h1>
<p>從第一個容器開始，親手串接多個服務，<br class="wide">最後獨立部署一套能從故障中復原的筆記系統。</p>
<div class="actions">
<a class="btn primary" data-resume href="lab1.html"><span>開始學習</span>{icon("arrow")}</a>
<a class="btn" href="prerequisites.html">{icon("terminal")}環境檢查</a>
</div></div>
<img class="harbor" src="assets/harbor.svg" alt="滿載貨櫃的船駛離碼頭">
</div></div>
<section class="wrap pathway" id="labs"><div class="section-title">
<h2>實作路徑</h2><a href="syllabus.html">查看完整課綱 {icon("right")}</a>
</div><div class="grid">{"".join(cards)}</div>
<p class="hint">進度由你自行勾選，只保存在這個瀏覽器。請用每個 Lab 的驗收測試確認成果。</p></section>""",
    )


def article(
    source: str, *, lab: Lab | None = None, worksheet: bool = False, active: str = "resources"
) -> str:
    toc = []
    if lab:
        title = lab.subtitle if not worksheet else f"Lab {lab.number} 學習單"
        intro = f'<div class="kicker">Lab 0{lab.number} · {escape(lab.title)}</div>'
        file, action = ("-worksheet.md", "下載學習單") if worksheet else (".zip", "下載起始包")
        jump = (
            f'<a class="btn" href="{lab.slug}.html">{icon("book")}回到教材</a>'
            if worksheet
            else f'<a class="btn" href="{lab.slug}-worksheet.html">{icon("book")}學習單</a>'
        )
        intro += f"""<h1>{escape(title)}</h1><div class="actions">
        <a class="btn primary" href="downloads/{lab.slug}{file}" download>{icon("download")}{action}</a>{jump}</div>"""
        if worksheet:
            source = source.split("\n", 1)[1]
        body = render(source, lab=None if worksheet else lab, toc=toc)
        if not worksheet:
            target = f"lab{lab.number + 1}" if lab.number < 3 else "transfer"
            text = f"前往 Lab {lab.number + 1}" if lab.number < 3 else "前往遷移評量"
            body += f'<a href="{target}.html" class="btn primary next">{text}{icon("arrow")}</a>'
        active = "index"
    else:
        title = source.splitlines()[0].removeprefix("# ")
        intro = ""
        body = render(source, toc=toc)
    return page(
        title,
        f"""<div class="wrap reader">
<aside><a class="back" href="index.html#labs">{icon("back")}回到實作路徑</a>
<details open><summary>頁面目錄</summary><nav aria-label="章節">{"".join(toc)}</nav></details></aside>
<article>{intro}{body}</article></div>""",
        active,
    )


def resources(labs: list[Lab]) -> str:
    starts = "".join(
        f'<li><a href="downloads/{lab.slug}.zip" download>{icon("download")} Lab {lab.number} · {escape(lab.subtitle)}</a>　<a href="{lab.slug}-worksheet.html">學習單</a></li>'
        for lab in labs
    )
    answers = "".join(
        f'<li><a href="downloads/{lab.slug}-solution.zip" download>Lab {lab.number} · {escape(lab.title)} ZIP</a></li>'
        for lab in labs
    )
    return page(
        "學習資源",
        f"""<article class="wrap resources"><h1>學習資源</h1>
<h2>開始前</h2><p><a href="prerequisites.html">環境檢查</a>　<a href="syllabus.html">課程大綱與 AI 使用原則</a></p>
<h2>起始包與學習單</h2><p>每個 ZIP 可獨立解壓。從 GUIDE.md 開始，將預測與證據寫入 worksheet.md。</p>
<ul>{starts}</ul>
<h2>評量與教學</h2>
<p><a href="grading-rubric.html">評分規準</a>　<a href="transfer.html">最後二十分鐘的遷移題</a></p>
<p><a href="teaching-guide.html">教師指南</a>　<a href="common-mistakes.html">常見錯誤與追問</a></p>
<details><summary>參考解答</summary><p>請先完成自己的部署，再解壓到另一個新目錄。先看 README.md，切勿覆蓋練習資料。</p><ul>{answers}</ul></details>
</article>""",
        "resources",
    )


class References(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key == "id":
                if value in self.ids:
                    raise ValueError(f"Duplicate id {value}")
                self.ids.add(value)
            if key in ("href", "src"):
                self.links.append(value)


def validate(root: Path) -> None:
    """Reject broken anchors, missing files and references escaping the static tree."""
    pages = {}
    for path in root.rglob("*.html"):
        parser = References()
        parser.feed(path.read_text())
        pages[path.resolve()] = parser
    for path, parser in pages.items():
        for link in parser.links:
            url = urlsplit(link)
            if url.scheme == "https" and url.hostname:
                continue
            target = (path.parent / unquote(url.path)).resolve() if url.path else path
            if (
                url.scheme
                or url.netloc
                or url.path.startswith("/")
                or not target.is_relative_to(root.resolve())
                or not target.is_file()
                or (
                    url.fragment
                    and (target not in pages or unquote(url.fragment) not in pages[target].ids)
                )
            ):
                raise ValueError(f"{path}: invalid link {link}")


def archive(lab: Lab, dest: Path, solution: bool) -> None:
    stem = lab.slug + ("-solution" if solution else "")
    with tempfile.TemporaryDirectory() as tmp:
        workspace = Path(tmp) / stem
        subprocess.run(
            [
                "sh",
                str(ROOT / "scripts/prepare.sh"),
                str(lab.number),
                str(workspace),
                *(["--solution"] if solution else []),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        with zipfile.ZipFile(dest / (stem + ".zip"), "w") as z:
            for path in sorted(workspace.rglob("*")):
                if path.is_file():
                    entry = zipfile.ZipInfo(path.relative_to(tmp).as_posix())
                    entry.external_attr = 0o100644 << 16
                    z.writestr(entry, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)


def build(dest: Path) -> None:
    """Build in a fresh directory so a failed build never publishes a partial course."""
    labs = read_labs()
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp)
        (stage / "downloads").mkdir()
        (stage / "assets").mkdir()
        for asset in (
            "style.css",
            "progress.js",
            "logo.svg",
            "harbor.svg",
            *(lab.slug + ".svg" for lab in labs),
        ):
            if (ASSETS / asset).is_symlink():
                raise ValueError(f"Unexpected symlink: {asset}")
            shutil.copyfile(ASSETS / asset, stage / "assets" / asset)
        (stage / "index.html").write_text(home(labs))
        (stage / "resources.html").write_text(resources(labs))
        for name in PAGES:
            directory = ROOT if name in ("prerequisites", "syllabus") else ROOT / "instructor"
            source = (directory / (name + ".md")).read_text()
            (stage / (name + ".html")).write_text(
                article(source, active="syllabus" if name == "syllabus" else "resources")
            )
        for lab in labs:
            (stage / "downloads" / (lab.slug + "-worksheet.md")).write_text(lab.worksheet)
            (stage / (lab.slug + ".html")).write_text(article(lab.guide, lab=lab))
            (stage / (lab.slug + "-worksheet.html")).write_text(
                article(lab.worksheet, lab=lab, worksheet=True)
            )
            for solution in (False, True):
                archive(lab, stage / "downloads", solution)
        validate(stage)
        marker = "Generated by website.build\n"
        if dest.is_symlink() or (
            dest.exists()
            and (
                not (dest / ".learndocker").is_file()
                or (dest / ".learndocker").read_text() != marker
            )
        ):
            raise ValueError(f"Refusing to replace unmanaged path: {dest}")
        (stage / ".learndocker").write_text(marker)
        if dest.exists():
            for old in dest.rglob("*"):
                if old.is_symlink() or not (stage / old.relative_to(dest)).exists():
                    raise ValueError(f"Move unexpected file outside output first: {old}")
            shutil.rmtree(dest)
        shutil.copytree(stage, dest)
    print(f"Built {len(labs)} labs, 6 ZIPs and {len(list(dest.glob('*.html')))} pages in {dest}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=ROOT / "dist")
    build(cli.parse_args().out)
