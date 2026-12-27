import json

import pytest

from exam_paper_maker.cli import main
from exam_paper_maker.core import PaperError, load_paper, prepare, render_html, render_markdown

EXAMPLES = __file__.rsplit("/tests/", 1)[0] + "/examples"


def test_load_json_sample_hindi_english():
    paper = load_paper(f"{EXAMPLES}/sample-questions.json")
    assert len(paper.questions) == 8
    assert paper.total_marks == 19
    assert "विज्ञान" in paper.subject
    assert paper.school.startswith("Sunrise")


def test_load_text_sample():
    paper = load_paper(f"{EXAMPLES}/sample-questions.txt")
    assert len(paper.questions) == 4
    assert paper.total_marks == 9
    assert paper.questions[0].answer == "56"


def test_sections_grouped_by_type():
    paper = load_paper(f"{EXAMPLES}/sample-questions.json")
    assert [k for k, _ in paper.sections()] == ["mcq", "short", "long"]


def test_markdown_paper_has_no_answers_key_has():
    paper = load_paper(f"{EXAMPLES}/sample-questions.json")
    body = render_markdown(paper)
    assert "Sunrise Public School" in body
    assert "Maximum Marks:** 19" in body
    assert "Answer:" not in body
    key = render_markdown(paper, answer_key=True)
    assert "Answer: (a) H2O" in key
    assert "Answer Key" in key


def test_html_escapes_and_printable():
    paper = load_paper(f"{EXAMPLES}/sample-questions.json")
    paper.questions[0].text = "Is 2 < 3 & 4 > 1?"
    html_out = render_html(paper, answer_key=True)
    assert "2 &lt; 3 &amp; 4 &gt; 1" in html_out
    assert "@media print" in html_out
    assert 'lang="en"' in html_out


def test_shuffle_seed_deterministic_and_answer_tracks_option():
    paper = load_paper(f"{EXAMPLES}/sample-questions.json")
    a = prepare(paper, shuffle=True, seed=42)
    b = prepare(paper, shuffle=True, seed=42)
    assert [q.text for q in a.questions] == [q.text for q in b.questions]
    assert [q.options for q in a.questions] == [q.options for q in b.questions]
    for q in a.questions:
        if q.qtype == "mcq":
            assert q.answer in q.options
    # original untouched
    assert paper.questions[0].text.startswith("What is the chemical")


def test_blueprint_by_difficulty_and_count():
    paper = load_paper(f"{EXAMPLES}/sample-questions.json")
    blueprint = json.loads(open(f"{EXAMPLES}/blueprint.json", encoding="utf-8").read())
    selected = prepare(paper, blueprint=blueprint, seed=7)
    assert len(selected.questions) == 7
    mcqs = [q for q in selected.questions if q.qtype == "mcq"]
    assert sorted(q.difficulty for q in mcqs) == ["easy", "easy", "hard", "medium"]


def test_blueprint_too_many_raises():
    paper = load_paper(f"{EXAMPLES}/sample-questions.json")
    with pytest.raises(PaperError, match="only 4 available"):
        prepare(paper, blueprint={"mcq": 99})


def test_invalid_mcq_answer_raises(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"questions": [
        {"type": "mcq", "text": "Q?", "options": ["a", "b"], "answer": "c"}]}), encoding="utf-8")
    with pytest.raises(PaperError, match="exactly match"):
        load_paper(bad)


def test_empty_and_missing_input_raise(tmp_path):
    empty = tmp_path / "empty.json"
    empty.write_text('{"questions": []}', encoding="utf-8")
    with pytest.raises(PaperError, match="no questions"):
        load_paper(empty)
    with pytest.raises(PaperError, match="not found"):
        load_paper(tmp_path / "nope.json")


def test_cli_generate_end_to_end(tmp_path):
    paper_out = tmp_path / "paper.html"
    key_out = tmp_path / "key.html"
    rc = main(["generate", f"{EXAMPLES}/sample-questions.json",
               "--out", str(paper_out), "--answer-key", str(key_out),
               "--shuffle", "--seed", "42",
               "--blueprint", f"{EXAMPLES}/blueprint.json"])
    assert rc == 0
    paper_html = paper_out.read_text(encoding="utf-8")
    key_html = key_out.read_text(encoding="utf-8")
    assert "Sunrise Public School" in paper_html
    assert "Answer:" not in paper_html
    assert "Answer:" in key_html
    assert paper_html.count('class="q"') == 7


def test_cli_validate_and_bad_format(tmp_path, capsys):
    assert main(["validate", f"{EXAMPLES}/sample-questions.txt"]) == 0
    assert "4 questions" in capsys.readouterr().out
    assert main(["generate", f"{EXAMPLES}/sample-questions.json",
                 "--out", str(tmp_path / "paper.docx")]) == 1
