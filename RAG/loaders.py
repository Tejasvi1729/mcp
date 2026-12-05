"""Document loading and conservative text normalization for supported formats."""

from __future__ import annotations

import ast
import hashlib
import re
import uuid
from pathlib import Path

from bs4 import BeautifulSoup
from docx import Document as WordDocument
from pypdf import PdfReader

from .types import ContentUnit, LoadedDocument

DOCUMENT_NAMESPACE = uuid.UUID("46c312b4-05d3-4e2f-9b9a-54d3a5fa7d18")

SUPPORTED_EXTENSIONS = {
    ".txt", ".md", ".markdown", ".pdf", ".docx", ".html", ".htm",
    ".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".go", ".rs",
    ".c", ".h", ".cc", ".cpp", ".hpp", ".cs", ".php", ".rb",
    ".swift", ".kt", ".kts", ".sql", ".sh", ".ps1", ".yml", ".yaml",
    ".json", ".toml", ".ini", ".xml", ".css", ".scss", ".vue", ".svelte",
}

CODE_EXTENSIONS = SUPPORTED_EXTENSIONS - {
    ".txt", ".md", ".markdown", ".pdf", ".docx", ".html", ".htm",
}
SKIP_DIRECTORY_NAMES = {".git", ".venv", "__pycache__", "node_modules", "dist", "build"}


def _clean(text: str) -> str:
    text = text.replace("\x00", "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = "\n".join(line.rstrip() for line in text.splitlines())
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _paragraph_units(text: str, section: str = "") -> list[ContentUnit]:
    return [
        ContentUnit(block.strip(), section=section, kind="prose")
        for block in re.split(r"\n\s*\n", _clean(text))
        if block.strip()
    ]


def _markdown_units(text: str) -> list[ContentUnit]:
    lines = _clean(text).splitlines()
    units: list[ContentUnit] = []
    section = ""
    buffer: list[str] = []
    in_fence = False

    def flush(kind: str = "prose") -> None:
        nonlocal buffer
        body = "\n".join(buffer).strip()
        if body:
            units.append(ContentUnit(body, section=section, kind=kind))
        buffer = []

    for line in lines:
        heading = re.match(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$", line)
        if heading and not in_fence:
            flush()
            section = heading.group(1).strip()
            continue
        if line.lstrip().startswith("```") or line.lstrip().startswith("~~~"):
            if not in_fence:
                flush()
                in_fence = True
                buffer.append(line)
            else:
                buffer.append(line)
                flush("code")
                in_fence = False
            continue
        if not in_fence and not line.strip():
            flush()
            continue
        buffer.append(line)
    flush("code" if in_fence else "prose")
    return units


def _python_units(text: str) -> list[ContentUnit]:
    """Keep Python functions/classes intact as semantic units where possible."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return _code_block_units(text)

    lines = text.splitlines()
    units: list[ContentUnit] = []
    preamble_start = 1
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            start = min(
                [node.lineno, *(decorator.lineno for decorator in getattr(node, "decorator_list", []))]
            )
            preamble = "\n".join(lines[preamble_start - 1 : start - 1]).strip()
            if preamble:
                units.append(ContentUnit(preamble, section="module", kind="code"))
            segment = "\n".join(lines[start - 1 : node.end_lineno]).strip()
            units.append(ContentUnit(segment, section=node.name, kind="code"))
            preamble_start = node.end_lineno + 1
    tail = "\n".join(lines[preamble_start - 1 :]).strip()
    if tail:
        units.append(ContentUnit(tail, section="module", kind="code"))
    return units or _code_block_units(text)


def _code_block_units(text: str) -> list[ContentUnit]:
    return [
        ContentUnit(block.strip(), section="", kind="code")
        for block in re.split(r"\n\s*\n", _clean(text))
        if block.strip()
    ]


class DocumentLoader:
    """Loads text, Markdown, PDF, DOCX, HTML, and common source-code files."""

    def load(self, path: str | Path) -> LoadedDocument:
        file_path = Path(path).expanduser().resolve()
        if not file_path.is_file():
            raise FileNotFoundError(f"Not a file: {file_path}")
        suffix = file_path.suffix.lower()
        if suffix not in SUPPORTED_EXTENSIONS:
            raise ValueError(f"Unsupported file type {suffix or '(no extension)'}: {file_path}")

        try:
            if suffix == ".pdf":
                units = self._load_pdf(file_path)
            elif suffix == ".docx":
                units = self._load_docx(file_path)
            elif suffix in {".html", ".htm"}:
                units = self._load_html(file_path)
            else:
                raw = file_path.read_text(encoding="utf-8-sig", errors="replace")
                if suffix in {".md", ".markdown"}:
                    units = _markdown_units(raw)
                elif suffix == ".py":
                    units = _python_units(raw)
                elif suffix in CODE_EXTENSIONS:
                    units = _code_block_units(raw)
                else:
                    units = _paragraph_units(raw)
        except Exception as error:
            raise RuntimeError(
                f"Could not read or parse {suffix} document {file_path} "
                f"({type(error).__name__}): {error}"
            ) from error

        units = [ContentUnit(_clean(unit.text), unit.section, unit.kind) for unit in units]
        units = [unit for unit in units if unit.text]
        normalized = "\n\n".join(
            f"{unit.section}\n{unit.kind}\n{unit.text}" for unit in units
        )
        content_hash = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
        source_path = str(file_path)
        document_id = str(uuid.uuid5(DOCUMENT_NAMESPACE, source_path.casefold()))
        return LoadedDocument(
            source_path=source_path,
            document_id=document_id,
            content_type=suffix.lstrip("."),
            units=tuple(units),
            content_hash=content_hash,
        )

    @staticmethod
    def _load_pdf(path: Path) -> list[ContentUnit]:
        units: list[ContentUnit] = []
        reader = PdfReader(str(path))
        for page_number, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            units.extend(_paragraph_units(text, section=f"Page {page_number}"))
        return units

    @staticmethod
    def _load_docx(path: Path) -> list[ContentUnit]:
        document = WordDocument(str(path))
        units: list[ContentUnit] = []
        section = ""
        for paragraph in document.paragraphs:
            text = _clean(paragraph.text)
            if not text:
                continue
            style_name = paragraph.style.name if paragraph.style else ""
            if style_name.lower().startswith("heading"):
                section = text
            else:
                units.append(ContentUnit(text, section=section, kind="prose"))
        return units

    @staticmethod
    def _load_html(path: Path) -> list[ContentUnit]:
        soup = BeautifulSoup(path.read_text(encoding="utf-8-sig", errors="replace"), "html.parser")
        for tag in soup(["script", "style", "noscript", "svg"]):
            tag.decompose()
        title = _clean(soup.title.get_text(" ", strip=True)) if soup.title else ""
        section = title
        units: list[ContentUnit] = []
        for tag in soup.find_all(["h1", "h2", "h3", "h4", "p", "li", "pre", "blockquote"]):
            text = _clean(tag.get_text(" ", strip=True))
            if not text:
                continue
            if tag.name in {"h1", "h2", "h3", "h4"}:
                section = text
            else:
                units.append(ContentUnit(text, section=section, kind="code" if tag.name == "pre" else "prose"))
        return units or _paragraph_units(soup.get_text("\n", strip=True), section=title)


def iter_supported_files(path: str | Path, recursive: bool = True) -> list[Path]:
    """Return supported files deterministically, excluding common generated dirs."""
    root = Path(path).expanduser().resolve()
    if root.is_file():
        return [root] if root.suffix.lower() in SUPPORTED_EXTENSIONS else []
    if not root.is_dir():
        raise FileNotFoundError(f"Path does not exist: {root}")
    if recursive:
        candidates = (
            candidate for candidate in root.rglob("*")
            if not any(part in SKIP_DIRECTORY_NAMES for part in candidate.parts)
        )
    else:
        candidates = root.iterdir()
    return sorted(
        (candidate for candidate in candidates
         if candidate.is_file() and candidate.suffix.lower() in SUPPORTED_EXTENSIONS),
        key=lambda item: str(item).casefold(),
    )

