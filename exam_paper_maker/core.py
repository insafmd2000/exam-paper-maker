"""Core logic for exam-paper-maker (stdlib only)."""
from __future__ import annotations

import html
import json
import random
import re
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path

QUESTION_TYPES = ("mcq", "short", "long")
DIFFICULTIES = ("easy", "medium", "hard")
SECTION_TITLES = {
    "mcq": ("Section A — Multiple Choice Questions", "खंड A — बहुविकल्पीय प्रश्न"),
    "short": ("Section B — Short Answer Questions", "खंड B — लघु उत्तरीय प्रश्न"),
    "long": ("Section C — Long Answer Questions", "खंड C — दीर्घ उत्तरीय प्रश्न"),
}


class PaperError(ValueError):
    """Raised for invalid question-bank / paper input."""


@dataclass
class Question:
    text: str
    qtype: str = "short"
    marks: float = 1
    difficulty: str = "medium"
    options: list = field(default_factory=list)
    answer: str = ""
    section: str = ""

    def validate(self, index: int) -> None:
        where = f"question {index + 1}"
        if not str(self.text).strip():
            raise PaperError(f"{where}: text is empty")
        if self.qtype not in QUESTION_TYPES:
            raise PaperError(f"{where}: type must be one of {QUESTION_TYPES}, got {self.qtype!r}")
        if self.difficulty not in DIFFICULTIES:
            raise PaperError(f"{where}: difficulty must be one of {DIFFICULTIES}")
        try:
            self.marks = float(self.marks)
        except (TypeError, ValueError):
            raise PaperError(f"{where}: marks must be a number") from None
        if self.marks <= 0:
            raise PaperError(f"{where}: marks must be positive")
        if self.marks == int(self.marks):
            self.marks = int(self.marks)
        if self.qtype == "mcq":
            if len(self.options) < 2:
                raise PaperError(f"{where}: MCQ needs at least 2 options")
            if not str(self.answer).strip():
                raise PaperError(f"{where}: MCQ needs an answer")
            if self.answer not in self.options:
                raise PaperError(f"{where}: MCQ answer must exactly match one option")
        self.options = [str(o) for o in self.options]
        self.answer = str(self.answer)


@dataclass
class Paper:
    school: str = ""
    exam: str = ""
    class_name: str = ""
    subject: str = ""
    duration: str = ""
    instructions: list = field(default_factory=list)
    questions: list = field(default_factory=list)
    language: str = "en"

    @property
    def total_marks(self):
        total = sum(q.marks for q in self.questions)
        return int(total) if float(total) == int(total) else total

    def sections(self):
        """Group questions by explicit section, else by type, preserving order."""
        groups: dict[str, list] = {}
        order: list[str] = []
        for q in self.questions:
            key = q.section or q.qtype
            if key not in groups:
                groups[key] = []
                order.append(key)
            groups[key].append(q)
        # Default type-sections in mcq/short/long order first.
        order.sort(key=lambda k: QUESTION_TYPES.index(k) if k in QUESTION_TYPES else 99)
        return [(k, groups[k]) for k in order]


def _question_from_dict(raw: dict, index: int) -> Question:
    if not isinstance(raw, dict):
        raise PaperError(f"question {index + 1}: must be an object")
    q = Question(
        text=str(raw.get("text", raw.get("question", ""))),
        qtype=str(raw.get("type", raw.get("qtype", "short"))).lower(),
        marks=raw.get("marks", 1),
        difficulty=str(raw.get("difficulty", "medium")).lower(),
        options=list(raw.get("options", []) or []),
        answer=raw.get("answer", ""),
        section=str(raw.get("section", "") or ""),
    )
    q.validate(index)
    return q


def load_paper(path) -> Paper:
    """Load a paper from JSON (.json) or pipe-delimited text (.txt).

    Text format, one question per line (``#`` lines are comments/metadata)::

        # school: Sunrise Public School
        # exam: Half Yearly Examination
        # class: 10
        # subject: Science / विज्ञान
        # duration: 3 hours
        mcq | 1 | easy | Water formula? | H2O; CO2; O2; NaCl | H2O
        short | 2 | medium | Define photosynthesis. | | <answer>
    """
    p = Path(path)
    if not p.exists():
        raise PaperError(f"input file not found: {p}")
    text = p.read_text(encoding="utf-8")
    if p.suffix.lower() == ".json":
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise PaperError(f"invalid JSON: {exc}") from None
        if isinstance(data, list):
            data = {"questions": data}
        if not isinstance(data, dict):
            raise PaperError("JSON root must be an object or a list of questions")
        paper = Paper(
            school=str(data.get("school", "")),
            exam=str(data.get("exam", "")),
            class_name=str(data.get("class", data.get("class_name", ""))),
            subject=str(data.get("subject", "")),
            duration=str(data.get("duration", "")),
            instructions=[str(i) for i in data.get("instructions", []) or []],
            language=str(data.get("language", "en")).lower(),
            questions=[_question_from_dict(q, i) for i, q in enumerate(data.get("questions", []) or [])],
        )
    else:
        paper = _load_text(text)
    if not paper.questions:
        raise PaperError("no questions found in input")
    if paper.language not in ("en", "hi"):
        raise PaperError("language must be 'en' or 'hi'")
    return paper


def _load_text(text: str) -> Paper:
    paper = Paper()
    meta_keys = {"school": "school", "exam": "exam", "class": "class_name",
                 "subject": "subject", "duration": "duration", "language": "language"}
    for lineno, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        if line.startswith("#"):
            body = line.lstrip("#").strip()
            if ":" in body:
                key, value = body.split(":", 1)
                key = key.strip().lower()
                if key in meta_keys:
                    setattr(paper, meta_keys[key], value.strip())
                elif key == "instruction":
                    paper.instructions.append(value.strip())
            continue
        parts = [part.strip() for part in line.split("|")]
        if len(parts) < 4:
            raise PaperError(f"line {lineno}: expected 'type | marks | difficulty | question | options | answer'")
        while len(parts) < 6:
            parts.append("")
        qtype, marks, difficulty, qtext, options_raw, answer = parts[:6]
        options = [o.strip() for o in options_raw.split(";") if o.strip()] if options_raw else []
        try:
            marks_val = float(marks)
        except ValueError:
            raise PaperError(f"line {lineno}: marks must be a number") from None
        q = Question(text=qtext, qtype=qtype.lower(), marks=marks_val,
                     difficulty=difficulty.lower(), options=options, answer=answer)
        q.validate(len(paper.questions))
        paper.questions.append(q)
    paper.language = paper.language.lower()
    return paper


def apply_blueprint(questions, blueprint: dict, seed=None):
    """Select questions per blueprint.

    Blueprint shape::

        {"mcq": {"count": 10, "difficulty": {"easy": 4, "medium": 4, "hard": 2}},
         "short": 5, "long": 3}

    A plain number means "pick that many of this type" (any difficulty).
    Selection is deterministic for a given seed.
    """
    if not isinstance(blueprint, dict) or not blueprint:
        raise PaperError("blueprint must be a non-empty JSON object")
    rng = random.Random(seed)
    selected: list = []
    for qtype, spec in blueprint.items():
        qtype = str(qtype).lower()
        if qtype not in QUESTION_TYPES:
            raise PaperError(f"blueprint: unknown question type {qtype!r}")
        pool = [q for q in questions if q.qtype == qtype]
        if isinstance(spec, (int, float)):
            spec = {"count": int(spec)}
        if not isinstance(spec, dict):
            raise PaperError(f"blueprint[{qtype!r}] must be a number or object")
        diff_spec = spec.get("difficulty") or {}
        if diff_spec:
            for difficulty, count in diff_spec.items():
                difficulty = str(difficulty).lower()
                if difficulty not in DIFFICULTIES:
                    raise PaperError(f"blueprint: unknown difficulty {difficulty!r}")
                sub = [q for q in pool if q.difficulty == difficulty]
                count = int(count)
                if count > len(sub):
                    raise PaperError(
                        f"blueprint wants {count} {difficulty} {qtype} questions, only {len(sub)} available")
                rng.shuffle(sub)
                selected.extend(sub[:count])
        else:
            count = int(spec.get("count", len(pool)))
            if count > len(pool):
                raise PaperError(f"blueprint wants {count} {qtype} questions, only {len(pool)} available")
            rng.shuffle(pool)
            selected.extend(pool[:count])
    if not selected:
        raise PaperError("blueprint selected no questions")
    return selected


def prepare(paper: Paper, shuffle=False, seed=None, blueprint=None) -> Paper:
    """Return a copy with blueprint selection and/or shuffling applied."""
    result = deepcopy(paper)
    if blueprint:
        result.questions = apply_blueprint(result.questions, blueprint, seed=seed)
    if shuffle:
        rng = random.Random(seed)
        # Shuffle within each section so sections stay intact.
        by_section: dict[str, list] = {}
        for q in result.questions:
            by_section.setdefault(q.section or q.qtype, []).append(q)
        for group in by_section.values():
            rng.shuffle(group)
        result.questions = [q for group in by_section.values() for q in group]
        # Re-sort into canonical section order for display.
        order = {name: i for i, name in enumerate(QUESTION_TYPES)}
        result.questions.sort(key=lambda q: order.get(q.section or q.qtype, 99))
        for q in result.questions:
            if q.qtype == "mcq":
                rng.shuffle(q.options)  # answer text unchanged, letter moves with it
    return result


def _labels(paper: Paper):
    hi = paper.language == "hi"
    return {
        "class": "कक्षा" if hi else "Class",
        "subject": "विषय" if hi else "Subject",
        "duration": "समय" if hi else "Time",
        "max_marks": "पूर्णांक" if hi else "Maximum Marks",
        "instructions": "निर्देश" if hi else "Instructions",
        "answer_key": "उत्तर कुंजी" if hi else "Answer Key",
        "marks": "अंक" if hi else "marks",
    }


def _section_title(key: str, paper: Paper) -> str:
    if key in SECTION_TITLES:
        en, hi = SECTION_TITLES[key]
        return hi if paper.language == "hi" else en
    return key


def _numbered(paper: Paper):
    n = 0
    for key, group in paper.sections():
        items = []
        for q in group:
            n += 1
            items.append((n, q))
        yield key, items


def render_markdown(paper: Paper, answer_key=False) -> str:
    labels = _labels(paper)
    lines: list[str] = []
    if paper.school:
        lines.append(f"# {paper.school}")
    if paper.exam:
        lines.append(f"## {paper.exam}" + (f" — {labels['answer_key']}" if answer_key else ""))
    meta = []
    if paper.class_name:
        meta.append(f"**{labels['class']}:** {paper.class_name}")
    if paper.subject:
        meta.append(f"**{labels['subject']}:** {paper.subject}")
    if paper.duration:
        meta.append(f"**{labels['duration']}:** {paper.duration}")
    meta.append(f"**{labels['max_marks']}:** {paper.total_marks}")
    lines.append(" | ".join(meta))
    lines.append("")
    if paper.instructions and not answer_key:
        lines.append(f"### {labels['instructions']}")
        lines.extend(f"{i}. {text}" for i, text in enumerate(paper.instructions, 1))
        lines.append("")
    for key, items in _numbered(paper):
        lines.append(f"### {_section_title(key, paper)}")
        lines.append("")
        for n, q in items:
            lines.append(f"**Q{n}.** {q.text}  _[{q.marks} {labels['marks']}]_")
            if q.qtype == "mcq":
                for i, opt in enumerate(q.options):
                    lines.append(f"   - ({chr(97 + i)}) {opt}")
            if answer_key:
                if q.qtype == "mcq":
                    letter = chr(97 + q.options.index(q.answer))
                    lines.append(f"   **Answer: ({letter}) {q.answer}**")
                elif q.answer:
                    lines.append(f"   **Answer:** {q.answer}")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_text(paper: Paper, answer_key=False) -> str:
    md = render_markdown(paper, answer_key=answer_key)
    text = re.sub(r"^#{1,3} ", "", md, flags=re.M)
    text = text.replace("**", "").replace("_", "")
    return text


_CSS = """
body{font-family:Georgia,'Noto Serif Devanagari',serif;max-width:800px;margin:24px auto;
padding:0 24px;color:#111;line-height:1.55}
h1,h2{text-align:center;margin:4px 0}
.meta{display:flex;justify-content:space-between;border-top:2px solid #111;
border-bottom:1px solid #111;padding:6px 0;margin:14px 0;flex-wrap:wrap;gap:8px}
h3{border-bottom:1px solid #999;padding-bottom:2px;margin-top:26px}
.q{margin:14px 0}.marks{float:right;font-style:italic}
ol.options{list-style:none;padding-left:28px;margin:4px 0}
.answer{background:#f2f7ee;border-left:3px solid #4a7c2f;padding:4px 10px;margin:4px 0 4px 28px}
@media print{body{margin:0;max-width:none} .q{page-break-inside:avoid}}
"""


def render_html(paper: Paper, answer_key=False) -> str:
    labels = _labels(paper)
    esc = html.escape
    parts = ["<!DOCTYPE html>",
             f'<html lang="{"hi" if paper.language == "hi" else "en"}"><head><meta charset="utf-8">',
             f"<title>{esc(paper.exam or 'Question Paper')}</title><style>{_CSS}</style></head><body>"]
    if paper.school:
        parts.append(f"<h1>{esc(paper.school)}</h1>")
    if paper.exam:
        title = paper.exam + (f" — {labels['answer_key']}" if answer_key else "")
        parts.append(f"<h2>{esc(title)}</h2>")
    meta = []
    if paper.class_name:
        meta.append(f"<span><b>{labels['class']}:</b> {esc(paper.class_name)}</span>")
    if paper.subject:
        meta.append(f"<span><b>{labels['subject']}:</b> {esc(paper.subject)}</span>")
    if paper.duration:
        meta.append(f"<span><b>{labels['duration']}:</b> {esc(paper.duration)}</span>")
    meta.append(f"<span><b>{labels['max_marks']}:</b> {paper.total_marks}</span>")
    parts.append(f'<div class="meta">{"".join(meta)}</div>')
    if paper.instructions and not answer_key:
        parts.append(f"<h3>{labels['instructions']}</h3><ol>")
        parts.extend(f"<li>{esc(i)}</li>" for i in paper.instructions)
        parts.append("</ol>")
    for key, items in _numbered(paper):
        parts.append(f"<h3>{esc(_section_title(key, paper))}</h3>")
        for n, q in items:
            parts.append(f'<div class="q"><span class="marks">[{q.marks} {labels["marks"]}]</span>'
                         f"<b>Q{n}.</b> {esc(q.text)}")
            if q.qtype == "mcq":
                parts.append('<ol class="options">')
                parts.extend(f"<li>({chr(97 + i)}) {esc(opt)}</li>" for i, opt in enumerate(q.options))
                parts.append("</ol>")
            if answer_key:
                if q.qtype == "mcq":
                    letter = chr(97 + q.options.index(q.answer))
                    parts.append(f'<div class="answer"><b>Answer: ({letter}) {esc(q.answer)}</b></div>')
                elif q.answer:
                    parts.append(f'<div class="answer"><b>Answer:</b> {esc(q.answer)}</div>')
            parts.append("</div>")
    parts.append("</body></html>")
    return "\n".join(parts) + "\n"


RENDERERS = {"html": render_html, "md": render_markdown, "markdown": render_markdown, "txt": render_text}
