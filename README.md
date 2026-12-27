# exam-paper-maker

[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

A small, dependency-free CLI for teachers: keep your questions in a JSON or
plain-text file, and generate a clean, printable question paper **plus a
separate answer key** — in English, Hindi, or both together.

Made for schools and coaching classes that still set papers by hand in Word
and re-type the answer key separately.

## Features

- **Question types:** MCQ (with options), short answer, long answer
- **Hindi + English:** bilingual questions, Hindi section headings/instructions
  (`"language": "hi"`), Devanagari-friendly print CSS
- **Proper paper layout:** school header, exam name, class, subject, time,
  maximum marks (auto-totalled), instructions, sections A/B/C
- **Separate answer key:** same numbering, correct option letter for MCQs
- **Shuffle with seed:** shuffle questions within sections and MCQ options so
  every class/section gets a different set — same seed reproduces the same paper
- **Blueprint:** pick how many questions of each type and difficulty
  (e.g. 10 MCQs: 4 easy, 4 medium, 2 hard) from a big question bank
- **Output formats:** printable HTML (open in browser → Print → PDF),
  Markdown, or plain text
- **Zero dependencies:** Python 3.10+ standard library only

## Install

```bash
git clone https://github.com/insafmd2000/exam-paper-maker.git
cd exam-paper-maker
pip install .
```

Or run without installing: `python -m exam_paper_maker --help`

## Usage

```bash
# Check a question bank
exam-paper-maker validate examples/sample-questions.json

# Generate paper + answer key
exam-paper-maker generate examples/sample-questions.json \
    --out paper.html --answer-key answer-key.html

# Shuffled set (seed 42) selected by blueprint
exam-paper-maker generate examples/sample-questions.json \
    --out paper.html --answer-key answer-key.html \
    --shuffle --seed 42 --blueprint examples/blueprint.json
```

Open `paper.html` in any browser and print it (Ctrl+P), or save as PDF.

## Question bank format

JSON (see `examples/sample-questions.json`):

```json
{
  "school": "Sunrise Public School / सनराइज़ पब्लिक स्कूल",
  "exam": "Half Yearly Examination 2026",
  "class": "10",
  "subject": "Science / विज्ञान",
  "duration": "3 hours",
  "language": "en",
  "instructions": ["All questions are compulsory."],
  "questions": [
    {"type": "mcq", "marks": 1, "difficulty": "easy",
     "text": "What is the chemical formula of water? / पानी का सूत्र क्या है?",
     "options": ["H2O", "CO2", "O2", "NaCl"], "answer": "H2O"},
    {"type": "short", "marks": 2, "difficulty": "medium",
     "text": "Define photosynthesis.", "answer": "..."}
  ]
}
```

Plain text also works (see `examples/sample-questions.txt`):

```text
# school: Sunrise Public School
# subject: Mathematics / गणित
mcq | 1 | easy | 7 x 8 = ? | 54; 56; 63; 48 | 56
short | 2 | easy | What is a prime number? | | A number with only two factors.
```

Blueprint (`examples/blueprint.json`):

```json
{"mcq": {"difficulty": {"easy": 2, "medium": 1, "hard": 1}}, "short": 2, "long": 1}
```

## Roadmap

- [ ] PDF output without a browser
- [ ] More Indian languages (Urdu, Bengali, Tamil, Telugu, Marathi)
- [ ] Import questions from CSV/Excel sheets teachers already have
- [ ] Per-student roll-number sets in one run

## Development

```bash
python -m pytest
```

## Honest note

This project was built with AI assistance and is maintained by
[Mohd Insaf](https://github.com/insafmd2000). Bug reports and pull requests
are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
