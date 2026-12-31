"""Render a validated lesson into a self-contained study page and a review card."""

import argparse
import hashlib
import html
import json
import re
from pathlib import Path


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"同一对象中出现重复字段 {key}")
        obj[key] = value
    return obj


def fields(obj, path, required, optional=()):
    if not isinstance(obj, dict):
        raise ValueError(f"{path} 应为对象")
    missing = set(required).difference(obj)
    extra = set(obj).difference(required, optional)
    if missing:
        raise ValueError(f"{path} 缺少字段 {', '.join(sorted(missing))}")
    if extra:
        raise ValueError(f"{path} 存在未定义字段 {', '.join(sorted(extra))}")


def clean(value, path):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{path} 需要非空文本")
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff]", value):
        raise ValueError(f"{path} 含无效字符")
    return value.strip().replace("\r\n", "\n").replace("\r", "\n")


def texts(obj, path, *keys):
    for key in keys:
        obj[key] = clean(obj[key], f"{path}.{key}")


def sequence(value, path, minimum=0):
    if not isinstance(value, list) or len(value) < minimum:
        raise ValueError(f"{path} 需要至少 {minimum} 项的列表")
    return enumerate(value)


def strings(obj, field, path, minimum):
    key = f"{path}.{field}"
    items = [clean(v, f"{key}[{i}]") for i, v in sequence(obj[field], key, minimum)]
    if len({" ".join(item.split()) for item in items}) != len(items):
        raise ValueError(f"{key} 存在重复内容")
    obj[field] = items


def validate(data):
    fields(data, "课程", ("course_id", "title", "goal", "units", "explain", "gaps"))
    texts(data, "课程", "course_id", "title", "goal")
    if "\n" in data["course_id"]:
        raise ValueError("课程.course_id 不能包含换行")
    for i, unit in sequence(data["units"], "units"):
        pos = f"units[{i}]"
        fields(unit, pos, ("title", "text", "source"), ("quiz",))
        texts(unit, pos, "title", "text", "source")
        if "quiz" in unit:
            q, pos = unit["quiz"], pos + ".quiz"
            fields(q, pos, ("prompt", "options", "answer", "why"))
            texts(q, pos, "prompt", "answer", "why")
            strings(q, "options", pos, 2)
            if q["answer"] not in q["options"]:
                raise ValueError(f"{pos}.answer 必须与一个选项完全相同")
    for i, question in sequence(data["explain"], "explain"):
        pos = f"explain[{i}]"
        fields(question, pos, ("prompt", "points", "source"))
        texts(question, pos, "prompt", "source")
        strings(question, "points", pos, 1)
    for i, gap in sequence(data["gaps"], "gaps"):
        pos = f"gaps[{i}]"
        fields(gap, pos, ("text", "source"))
        texts(gap, pos, "text", "source")
    if not any(data[k] for k in ("units", "explain", "gaps")):
        raise ValueError("至少需要一条知识卡、讲解题或待核对项")


def md(text):
    # User text is never used as Markdown, an HTML tag, or a link destination.
    value = html.escape(" ".join(text.splitlines()), quote=False)
    value = re.sub(r"([\\\x60*_\[\]|~$])", r"\\\1", value)
    return re.sub(r"^([#=+\-]|\d+[.)])(?=\s)", lambda m: m[0][:-1] + "\\" + m[0][-1], value)


def handout(course):
    lines = ["# " + md(course["title"]), "", md(course["goal"]), ""]
    questions = [u for u in course["units"] if "quiz" in u]
    if questions:
        lines += ["## 先试一试", ""]
        for n, u in enumerate(questions, 1):
            q = u["quiz"]
            lines += [f"**{n} · {md(q['prompt'])}**", ""]
            lines += [f"- {i}）{md(o)}" for i, o in enumerate(q["options"], 1)]
            lines += [""]
    if course["explain"]:
        lines += ["## 用自己的话说", ""]
        lines += [f"{i}. {md(q['prompt'])}" for i, q in enumerate(course["explain"], 1)]
        lines += [""]
    if course["units"]:
        lines += ["## 知识卡", ""]
        for u in course["units"]:
            lines += ["### " + md(u["title"]), "", md(u["text"]), "",
                      "出处 · " + md(u["source"]), ""]
    if questions:
        lines += ["## 单选答案与理由", ""]
        for i, u in enumerate(questions, 1):
            q = u["quiz"]
            choice = q["options"].index(q["answer"]) + 1
            lines += [f"**{i} · 选 {choice}）{md(q['answer'])}**", "",
                      md(q["why"]), "", "出处 · " + md(u["source"]), ""]
    if course["explain"]:
        lines += ["## 讲解自评要点", ""]
        for i, q in enumerate(course["explain"], 1):
            lines += [f"**{i} · {md(q['prompt'])}**", ""]
            lines += ["- " + md(p) for p in q["points"]]
            lines += ["", "出处 · " + md(q["source"]), ""]
    if course["gaps"]:
        lines += ["## 待核对 · 不计入练习", ""]
        for gap in course["gaps"]:
            lines += ["- " + md(gap["text"]) + "（" + md(gap["source"]) + "）"]
    return "\n".join(lines).rstrip() + "\n"


def webpage(course):
    template = (Path(__file__).resolve().parents[1] / "assets" / "page.html").read_text(encoding="utf-8")
    raw = json.dumps(course, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    version = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]
    safe = (
        raw.replace("&", r"\u0026")
        .replace("<", r"\u003c")
        .replace(">", r"\u003e")
        .replace("\u2028", r"\u2028")
        .replace("\u2029", r"\u2029")
    )
    if template.count("@@VERSION@@") != 1 or template.count("@@LESSON@@") != 1:
        raise ValueError("页面模板缺少唯一占位符")
    return template.replace("@@VERSION@@", version).replace("@@LESSON@@", safe)


def main():
    parser = argparse.ArgumentParser(description="用整理好的课程 JSON 生成离线复习页和手卡")
    parser.add_argument("course", type=Path, help="课程 JSON")
    parser.add_argument("output", type=Path, help="成品目录")
    args = parser.parse_args()
    try:
        course = json.loads(args.course.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)
        validate(course)
        files = {"复习页.html": webpage(course), "复习手卡.md": handout(course)}
        args.output.mkdir(exist_ok=True, parents=True)
        for name in files:
            path = args.output / name
            if path.exists() or path.is_symlink():
                raise ValueError(f"{name} 已存在，请换一个输出目录")
        created = []
        try:
            for name, content in files.items():
                path = args.output / name
                with path.open("x", encoding="utf-8", newline="\n") as target:
                    created.append(path)
                    target.write(content)
        except OSError:
            for path in created:
                path.unlink(missing_ok=True)
            raise
        for path in created:
            print(path)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
