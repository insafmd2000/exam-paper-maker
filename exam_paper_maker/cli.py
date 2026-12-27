"""Command-line interface for exam-paper-maker."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core import RENDERERS, PaperError, load_paper, prepare

_FORMAT_BY_SUFFIX = {".html": "html", ".htm": "html", ".md": "md", ".markdown": "md", ".txt": "txt"}


def _format_for(path: str, override):
    if override:
        return override
    fmt = _FORMAT_BY_SUFFIX.get(Path(path).suffix.lower())
    if not fmt:
        raise PaperError(f"cannot guess format from {path!r}; use .html, .md or .txt, or pass --format")
    return fmt


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="exam-paper-maker",
        description="Generate a printable question paper + answer key from a JSON/text question bank.")
    sub = parser.add_subparsers(dest="command", required=True)

    gen = sub.add_parser("generate", help="generate question paper (and answer key)")
    gen.add_argument("input", help="question bank: .json or .txt")
    gen.add_argument("--out", required=True, help="output paper file (.html/.md/.txt)")
    gen.add_argument("--answer-key", help="also write a separate answer key file")
    gen.add_argument("--format", choices=sorted(RENDERERS), help="override output format")
    gen.add_argument("--shuffle", action="store_true",
                     help="shuffle questions within sections and MCQ options")
    gen.add_argument("--seed", type=int, help="seed for shuffle/blueprint (same seed = same paper)")
    gen.add_argument("--blueprint", help="JSON file selecting how many questions per type/difficulty")

    val = sub.add_parser("validate", help="check a question bank and print a summary")
    val.add_argument("input", help="question bank: .json or .txt")
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        paper = load_paper(args.input)
        if args.command == "validate":
            counts = {}
            for q in paper.questions:
                counts[q.qtype] = counts.get(q.qtype, 0) + 1
            print(f"OK: {len(paper.questions)} questions {counts}, total marks {paper.total_marks}")
            return 0

        blueprint = None
        if args.blueprint:
            blueprint = json.loads(Path(args.blueprint).read_text(encoding="utf-8"))
        paper = prepare(paper, shuffle=args.shuffle, seed=args.seed, blueprint=blueprint)

        fmt = _format_for(args.out, args.format)
        Path(args.out).write_text(RENDERERS[fmt](paper), encoding="utf-8")
        print(f"Wrote {args.out} ({len(paper.questions)} questions, {paper.total_marks} marks)")
        if args.answer_key:
            key_fmt = _format_for(args.answer_key, args.format)
            Path(args.answer_key).write_text(RENDERERS[key_fmt](paper, answer_key=True), encoding="utf-8")
            print(f"Wrote {args.answer_key} (answer key)")
        return 0
    except (PaperError, OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
