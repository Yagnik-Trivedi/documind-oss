"""Turn files into a flat list of blocks (headings + paragraphs) that remember their page number.

Page numbers are what make citations clickable, so every block keeps one.
"""

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import pymupdf  # PyMuPDF

BOLD_FLAG = 16  # PyMuPDF span flag for bold text
_ZERO_WIDTH_RE = re.compile(r"[\u00ad\u200b-\u200d\ufeff]")
_CTRL_PUA_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ue000-\uf8ff]")
_BLANK_RUN_RE = re.compile(r"_{3,}")
_EXPLICIT_PAGE_RE = re.compile(r"^page\s+\d+(?:\s+of\s+\d+)?$", re.I)
_HEADING_ENDINGS = (".", ":", ";", ",", "।", "॥")


@dataclass
class Block:
    text: str
    page: int  # 1-based
    kind: str = "para"  # "heading" | "para"
    level: int = 0  # heading level (1 = biggest)


SUPPORTED = {".pdf": "application/pdf", ".md": "text/markdown", ".txt": "text/plain"}


def parse_file(path: str | Path) -> tuple[list[Block], int]:
    path = Path(path)
    ext = path.suffix.lower()
    if ext == ".pdf":
        return parse_pdf(path)
    if ext in (".md", ".txt"):
        return parse_markdown(path.read_text(encoding="utf-8", errors="replace")), 1
    raise ValueError(f"unsupported file type: {ext}")


def _clean(text: str) -> str:
    text = _ZERO_WIDTH_RE.sub("", text)
    text = unicodedata.normalize("NFC", text)
    text = _CTRL_PUA_RE.sub(" ", text)
    text = _BLANK_RUN_RE.sub(" ", text)
    text = re.sub(r"([a-z])-\s+([a-z])", r"\1\2", text)  # re-join words hyphenated across lines
    return re.sub(r"\s+", " ", text).strip()


def _body_size(size_chars: dict[float, int]) -> float:
    """Body text size = the font size most characters are set in (character-weighted median)."""
    if not size_chars:
        return 10.0
    total, acc = sum(size_chars.values()), 0
    for size in sorted(size_chars):
        acc += size_chars[size]
        if acc * 2 >= total:
            return size
    return 10.0


def _find_dict_span(lines: list[str], start: int, target: str) -> tuple[int, int] | None:
    compact_target = re.sub(r"\s+", "", target)
    if not compact_target:
        return None
    for j in range(start, len(lines)):
        if not lines[j] or _EXPLICIT_PAGE_RE.fullmatch(lines[j]):
            continue
        acc: list[str] = []
        end = j
        while end < len(lines):
            if lines[end] and not _EXPLICIT_PAGE_RE.fullmatch(lines[end]):
                acc.append(lines[end])
                joined = _clean(" ".join(acc))
                if joined == target or re.sub(r"\s+", "", joined) == compact_target:
                    return j, end + 1
                if len(joined) > len(target) + 8:
                    break
            elif acc:
                break
            end += 1
    return None


def _recover_page_with_dict(
    page: pymupdf.Page,
    page_no: int,
    dict_items: list[tuple[str, int, float | None, bool]],
) -> list[tuple[str, int, float | None, bool]]:
    """Recover missed plain text in document order while preserving extractable dict blocks and headings."""
    lines = [_clean(raw_line) for raw_line in page.get_text("text").splitlines()]
    spans: dict[int, tuple[int, tuple[str, int, float | None, bool]]] = {}
    unmatched: list[tuple[str, int, float | None, bool]] = []
    search_from = 0
    for item in dict_items:
        if _EXPLICIT_PAGE_RE.fullmatch(item[0]):
            continue
        if span := _find_dict_span(lines, search_from, item[0]):
            spans[span[0]] = (span[1], item)
            search_from = span[1]
        else:
            unmatched.append(item)

    recovered: list[tuple[str, int, float | None, bool]] = []
    buf: list[str] = []
    buf_chars = 0

    def flush() -> None:
        nonlocal buf_chars
        if buf:
            text = _clean(" ".join(buf))
            if text:
                recovered.append((text, page_no, None, False))
            buf.clear()
            buf_chars = 0

    idx = 0
    while idx < len(lines):
        if idx in spans:
            flush()
            end_idx, item = spans[idx]
            recovered.append(item)
            idx = end_idx
            continue
        line = lines[idx]
        if not line:
            flush()
        elif not _EXPLICIT_PAGE_RE.fullmatch(line):
            if buf and (buf_chars >= 320 or re.match(r"^\d{1,2}\s+\D", line)):
                flush()
            buf.append(line)
            buf_chars += len(line)
        idx += 1
    flush()

    compact_plain = re.sub(r"\s+", "", " ".join(lines))
    for item in unmatched:
        if re.sub(r"\s+", "", item[0]) not in compact_plain:
            recovered.append(item)
    return recovered


def _extract_dict_blocks(
    dict_blocks: list[dict], page_no: int, size_chars: dict[float, int]
) -> list[tuple[str, int, float | None, bool]]:
    items: list[tuple[str, int, float | None, bool]] = []
    for b in dict_blocks:
        if b.get("type") != 0:  # 0 = text block; skip images
            continue
        lines, sizes, all_bold = [], [], True
        for line in b["lines"]:
            t = "".join(s["text"] for s in line["spans"]).strip()
            if t:
                lines.append(t)
            for s in line["spans"]:
                if s["text"].strip():
                    sizes.append(s["size"])
                    size_chars[round(s["size"], 1)] = size_chars.get(round(s["size"], 1), 0) + len(s["text"])
                    all_bold = all_bold and bool(s["flags"] & BOLD_FLAG)
        text = _clean(" ".join(lines))
        if text:
            items.append((text, page_no, max(sizes), all_bold))
    return items


def parse_pdf(path: Path) -> tuple[list[Block], int]:
    doc = pymupdf.open(path)
    raw: list[tuple[str, int, float | None, bool]] = []
    size_chars: dict[float, int] = {}  # font size -> number of characters set in it
    for page_no, page in enumerate(doc, start=1):
        pg_sizes: dict[float, int] = {}
        page_raw = _extract_dict_blocks(page.get_text("dict")["blocks"], page_no, pg_sizes)
        for sz, cnt in pg_sizes.items():
            size_chars[sz] = size_chars.get(sz, 0) + cnt
        dict_len = sum(len(t) for t, *_ in page_raw)
        plain_len = len(_clean(page.get_text("text")))
        if plain_len > dict_len + 40 and dict_len < plain_len * 0.7:
            raw.extend(_recover_page_with_dict(page, page_no, page_raw))
            continue
        raw.extend(page_raw)
    page_count = doc.page_count
    doc.close()

    body = _body_size(size_chars)
    blocks: list[Block] = []
    for text, page_no, size, bold in raw:
        looks_short = len(text) <= 120 and not text.endswith(_HEADING_ENDINGS)
        bigger = size is not None and size >= body * 1.15
        if looks_short and size is not None and (bigger or (bold and size >= body * 0.98)):
            level = 1 if size >= body * 1.5 else 2 if bigger else 3
            blocks.append(Block(text, page_no, "heading", level))
        else:
            blocks.append(Block(text, page_no))
    return blocks, page_count


def unread_pages(path: str | Path) -> list[int]:
    """Pages with a picture but no text, such as scans. Empty pages don't count."""
    if Path(path).suffix.lower() != ".pdf":
        return []
    with pymupdf.open(path) as doc:
        return [n for n, page in enumerate(doc, start=1) if page.get_images() and not page.get_text().strip()]


def parse_markdown(text: str) -> list[Block]:
    blocks: list[Block] = []
    para: list[str] = []

    def flush() -> None:
        if para:
            blocks.append(Block(_clean(" ".join(para)), 1))
            para.clear()

    for line in text.splitlines():
        m = re.match(r"^(#{1,6})\s+(.*)", line)
        if m:
            flush()
            blocks.append(Block(m.group(2).strip(), 1, "heading", len(m.group(1))))
        elif not line.strip():
            flush()
        else:
            para.append(line.strip())
    flush()
    return blocks
