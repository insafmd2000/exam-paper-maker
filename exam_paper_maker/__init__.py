"""exam-paper-maker: printable question papers + answer keys from a question bank."""

from .core import Paper, PaperError, Question, load_paper, prepare, render_html, render_markdown, render_text

__version__ = "0.1.0"
__all__ = ["Paper", "PaperError", "Question", "load_paper", "prepare",
           "render_html", "render_markdown", "render_text", "__version__"]
