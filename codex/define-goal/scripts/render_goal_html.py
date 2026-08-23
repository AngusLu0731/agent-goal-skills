#!/usr/bin/env python3
"""render_goal_html.py — 把 define-goal / goal-to-spec 產出的 md 單向再生成 HTML。

用法：
    python3 render_goal_html.py <md 路徑> [-o 輸出路徑] [--mode goal|spec]

預設輸出：同目錄、同檔名、副檔名換成 .html。
mode 預設由檔名判定（`*-spec.md` → spec，其餘 → goal），可用 --mode 覆寫。

md 是唯一真相來源。產出的 HTML 請勿手改——下次 render 會整份覆蓋；要改內容改 md 後重跑，
要改排版改同一個 skill 的 assets/goal-template.html。只用標準庫，無第三方相依。
"""

import html
import re
import sys
from datetime import datetime
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "goal-template.html"
USAGE = "usage: python3 render_goal_html.py <md 路徑> [-o 輸出路徑] [--mode goal|spec]"

STATUS_CLASS = {"草稿": "st-draft", "定稿": "st-final", "已完成": "st-done", "放棄": "st-drop"}
CALLOUT_SECTIONS = {"給執行 agent 的指示"}
MANUAL_SECTIONS = {"人工驗收清單"}
HANDOFF_SECTIONS = {"交棒指令"}
NONE_VALUES = {"無", "無。", "- 無", "（無）", "none", "None"}

_CHECK_RE = re.compile(r"^[-*]\s+\[([ xX])\]\s+(.*)$")
_ULIST_RE = re.compile(r"^[-*]\s+(?!\[[ xX]\]\s)(.*)$")
_OLIST_RE = re.compile(r"^\d+\.\s+(.*)$")
_H_RE = re.compile(r"^(#{2,6})\s+(.*)$")
_BOLD_HEAD_RE = re.compile(r"^\*\*(.+?)\*\*(（[^）]*）)?\s*$")
_FIELD_RE = re.compile(r"^\*\*(.+?)\*\*[：:]\s*(.*)$")
_FENCE_RE = re.compile(r"^\s*```")


class RenderError(Exception):
    pass


# ---------------------------------------------------------------- inline


def inline(text):
    out = html.escape(text, quote=False)
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    out = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', out)
    out = out.replace("🔧", '<span class="badge-tool">🔧</span>')
    out = out.replace("⚠️", '<span class="badge-warn">⚠️</span>')
    return out


def _cells(row):
    row = row.strip()
    if row.startswith("|"):
        row = row[1:]
    if row.endswith("|"):
        row = row[:-1]
    return [c.strip() for c in row.split("|")]


def _is_sep(row):
    return all(re.fullmatch(r":?-{2,}:?", c) for c in _cells(row) if c != "")


def _render_table(rows):
    head, body = rows[0], rows[2:]
    out = ["<table>", "<thead><tr>"]
    out += ["<th>%s</th>" % inline(c) for c in _cells(head)]
    out.append("</tr></thead><tbody>")
    for r in body:
        out.append("<tr>" + "".join("<td>%s</td>" % inline(c) for c in _cells(r)) + "</tr>")
    out.append("</tbody></table>")
    return "".join(out)


# ---------------------------------------------------------------- blocks


def md_to_html(lines):
    """把 md 區塊機械轉成 HTML。支援：h2-h6／有序無序清單／checkbox／表格／
    fenced code／blockquote／段落。刻意不支援其餘語法——這兩支 skill 產出的
    md 結構是固定且已知的，通用 parser 只會帶來難查的錯誤。"""
    out = []
    i, n = 0, len(lines)
    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # fenced code
        if _FENCE_RE.match(line):
            i += 1
            buf = []
            while i < n and not _FENCE_RE.match(lines[i]):
                buf.append(lines[i])
                i += 1
            i += 1  # 收掉結尾 fence
            out.append("<pre><code>%s</code></pre>" % html.escape("\n".join(buf), quote=False))
            continue

        # table
        if stripped.startswith("|") and i + 1 < n and _is_sep(lines[i + 1]):
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append(lines[i])
                i += 1
            if len(rows) >= 2:
                out.append(_render_table(rows))
            continue

        # heading
        m = _H_RE.match(stripped)
        if m:
            lvl = min(len(m.group(1)), 6)
            out.append("<h%d>%s</h%d>" % (lvl, inline(m.group(2)), lvl))
            i += 1
            continue

        # blockquote
        if stripped.startswith(">"):
            buf = []
            while i < n and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append("<blockquote>%s</blockquote>" % inline(" ".join(buf)))
            continue

        # checkbox list
        if _CHECK_RE.match(stripped):
            items = []
            while i < n and _CHECK_RE.match(lines[i].strip()):
                mm = _CHECK_RE.match(lines[i].strip())
                cls = "done" if mm.group(1).lower() == "x" else "todo"
                items.append('<li class="%s">%s</li>' % (cls, inline(mm.group(2))))
                i += 1
            out.append('<ul class="checklist">%s</ul>' % "".join(items))
            continue

        # unordered list
        if _ULIST_RE.match(stripped):
            items = []
            while i < n and _ULIST_RE.match(lines[i].strip()):
                items.append("<li>%s</li>" % inline(_ULIST_RE.match(lines[i].strip()).group(1)))
                i += 1
            out.append("<ul>%s</ul>" % "".join(items))
            continue

        # ordered list
        if _OLIST_RE.match(stripped):
            items = []
            while i < n and _OLIST_RE.match(lines[i].strip()):
                items.append("<li>%s</li>" % inline(_OLIST_RE.match(lines[i].strip()).group(1)))
                i += 1
            out.append("<ol>%s</ol>" % "".join(items))
            continue

        # paragraph
        buf = []
        while i < n and lines[i].strip() and not _is_block_start(lines[i]):
            buf.append(lines[i].strip())
            i += 1
        if buf:
            out.append("<p>%s</p>" % inline(" ".join(buf)))
        else:
            i += 1
    return "\n".join(out)


def _is_block_start(line):
    s = line.strip()
    return bool(
        _FENCE_RE.match(line)
        or _H_RE.match(s)
        or _CHECK_RE.match(s)
        or _ULIST_RE.match(s)
        or _OLIST_RE.match(s)
        or s.startswith(">")
        or s.startswith("|")
    )


# ---------------------------------------------------------------- 切段


def split_goal(lines):
    """目標檔：`## 目標：<slug>` 當標題，`**欄位**：值` 收成 meta，
    `**區塊名**` 獨佔一行者當段落標題。"""
    title, fields, sections = "", [], []
    cur_name, cur_lines = None, []
    for raw in lines:
        s = raw.strip()
        m = _H_RE.match(s)
        if m and len(m.group(1)) == 2 and not title:
            title = m.group(2).split("：", 1)[-1].strip()
            continue
        mh = _BOLD_HEAD_RE.match(s)
        if mh:
            if cur_name is not None:
                sections.append((cur_name, cur_lines))
            cur_name, cur_lines = (mh.group(1) + (mh.group(2) or "")).strip(), []
            continue
        mf = _FIELD_RE.match(s)
        if mf and cur_name is None:
            fields.append((mf.group(1).strip(), mf.group(2).strip()))
            continue
        if cur_name is None:
            continue
        cur_lines.append(raw)
    if cur_name is not None:
        sections.append((cur_name, cur_lines))
    return title, fields, sections


def split_spec(lines):
    """spec 檔：`## ` 當段落標題。"""
    sections = []
    cur_name, cur_lines = None, []
    for raw in lines:
        m = _H_RE.match(raw.strip())
        if m and len(m.group(1)) == 2:
            if cur_name is not None:
                sections.append((cur_name, cur_lines))
            cur_name, cur_lines = m.group(2).strip(), []
            continue
        if cur_name is None:
            continue
        cur_lines.append(raw)
    if cur_name is not None:
        sections.append((cur_name, cur_lines))
    return sections


# ---------------------------------------------------------------- 組裝


def _section_text(sections, name):
    for sec_name, sec_lines in sections:
        if sec_name.startswith(name):
            return "\n".join(l for l in sec_lines if l.strip()).strip()
    return ""


def count_checks(sections, name="驗收準則"):
    done = total = 0
    for sec_name, sec_lines in sections:
        if not sec_name.startswith(name):
            continue
        for l in sec_lines:
            m = _CHECK_RE.match(l.strip())
            if m:
                total += 1
                done += 1 if m.group(1).lower() == "x" else 0
    return done, total


def build_badges(mode, fields, sections, body):
    out = []
    fmap = {k: v for k, v in fields}
    status = fmap.get("狀態", "").strip()
    if status:
        first = re.split(r"[｜|/、]", status)[0].strip()
        out.append('<span class="badge %s">%s</span>' % (STATUS_CLASS.get(first, "st-draft"), html.escape(first)))
    ticket = fmap.get("票號", "").strip()
    if ticket and ticket not in NONE_VALUES:
        out.append('<span class="badge badge-ticket">%s</span>' % html.escape(ticket))
    done, total = count_checks(sections)
    if total:
        out.append('<span class="badge badge-prog">驗收準則 %d/%d</span>' % (done, total))
    n_tool, n_warn = body.count("🔧"), body.count("⚠️")
    if n_tool:
        out.append('<span class="badge badge-tooln">🔧 需補測試 ×%d</span>' % n_tool)
    if n_warn:
        out.append('<span class="badge badge-warnn">⚠️ 需人工判定 ×%d</span>' % n_warn)
    if mode == "spec":
        out.append('<span class="badge">spec</span>')
    return "\n".join("    " + b for b in out)


def build_gate(mode, sections):
    if mode != "spec":
        return ""
    txt = _section_text(sections, "未決爭點")
    clear = txt.strip() in NONE_VALUES or not txt.strip()
    if clear:
        return (
            '<div class="gate gate-clear">未決爭點：無 — 可產出交棒指令'
            '<span class="sub">全部爭點已定案，執行 agent 不會需要自行猜測。</span></div>'
        )
    return (
        '<div class="gate gate-open">未決爭點未清 — 不得產出交棒指令'
        '<span class="sub">交棒條件明言要 agent 不要停下來問使用者，留著爭點它只會自己猜。'
        '請先把下方〈未決爭點〉拍完。</span></div>'
    )


def build_sections(sections):
    out = []
    for name, lines in sections:
        base = name.split("（", 1)[0].strip()
        cls = "card"
        if base in CALLOUT_SECTIONS:
            cls += " callout"
        elif base in MANUAL_SECTIONS:
            cls += " manual"
        body = md_to_html(lines)
        if base in HANDOFF_SECTIONS:
            head = ('<h2>%s<button class="copy" data-target="handoff" type="button">複製</button></h2>'
                    % inline(name))
            out.append('<section class="%s">%s\n<div class="handoff" id="handoff">%s</div>\n</section>'
                       % (cls, head, body))
        else:
            out.append('<section class="%s"><h2>%s</h2>\n%s\n</section>' % (cls, inline(name), body))
    return "\n\n".join(out)


def build_fields(fields):
    rows = [f for f in fields if f[0] != "狀態"]
    if not rows:
        return ""
    dl = "".join("<dt>%s</dt><dd>%s</dd>" % (inline(k), inline(v) if v else "—") for k, v in rows)
    return '<div class="fields"><dl>%s</dl></div>' % dl


def render(md_text, src_path, mode):
    lines = md_text.splitlines()
    if mode == "spec":
        sections = split_spec(lines)
        fields = []
        title = src_path.stem
        if not sections:
            raise RenderError("spec 模式找不到任何 `## ` 段落標題：%s" % src_path)
    else:
        title, fields, sections = split_goal(lines)
        title = title or src_path.stem
        if not sections:
            raise RenderError("goal 模式找不到任何 `**區塊名**` 段落標題：%s" % src_path)

    tpl = TEMPLATE.read_text(encoding="utf-8")
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    src_name = src_path.name
    subs = {
        "PAGE_TITLE": "%s · %s" % (title, "spec" if mode == "spec" else "goal"),
        "DOC_TITLE": html.escape(title),
        "BADGES": build_badges(mode, fields, sections, md_text),
        "META_LINE": "由 <code>%s</code> 經 <code>render_goal_html.py</code> 再生 · %s"
        % (html.escape(src_name), stamp),
        "GATE": build_gate(mode, sections),
        "SECTIONS": build_fields(fields) + ("\n\n" if fields else "") + build_sections(sections),
        "FOOTER_NOTE": "本頁由 <code>%s</code> 自動再生——請勿手改；內容修訂請改 md 後重跑 "
        "<code>render_goal_html.py</code>。" % html.escape(src_name),
    }
    for k, v in subs.items():
        tpl = tpl.replace("{{%s}}" % k, v)
    return tpl


# ---------------------------------------------------------------- CLI


def main(argv):
    args, out_path, mode = [], None, None
    i = 1
    while i < len(argv):
        a = argv[i]
        if a == "-o":
            i += 1
            if i >= len(argv):
                print(USAGE, file=sys.stderr)
                return 2
            out_path = Path(argv[i])
        elif a == "--mode":
            i += 1
            if i >= len(argv) or argv[i] not in ("goal", "spec"):
                print(USAGE, file=sys.stderr)
                return 2
            mode = argv[i]
        elif a in ("-h", "--help"):
            print(USAGE)
            return 0
        else:
            args.append(a)
        i += 1

    if len(args) != 1:
        print(USAGE, file=sys.stderr)
        return 2

    src = Path(args[0]).expanduser().resolve()
    if not src.is_file():
        print("找不到檔案：%s" % src, file=sys.stderr)
        return 1
    if not TEMPLATE.is_file():
        print("找不到 template：%s" % TEMPLATE, file=sys.stderr)
        return 1

    if mode is None:
        mode = "spec" if src.name.endswith("-spec.md") else "goal"
    if out_path is None:
        out_path = src.with_suffix(".html")

    try:
        page = render(src.read_text(encoding="utf-8"), src, mode)
    except RenderError as e:
        print("render 失敗：%s" % e, file=sys.stderr)
        return 1

    out_path.write_text(page, encoding="utf-8")
    print(out_path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
