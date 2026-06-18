"""doc-mcp-server: Document Processing MCP Server v0.2.0

Provides document processing via MCP protocol:
- Markdown/Text to PDF with proper formatting
- PDF text extraction
- PDF merging
- Text analysis and conversion
- Web page to PDF (from URL)
"""

import json
import os
import re
import tempfile
from urllib.parse import urlparse
import urllib.request

from fpdf import FPDF
import fitz  # PyMuPDF
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("doc-mcp-server")


# ─── Utilities ─────────────────────────────────────────────────────────

def resolve_input(source: str) -> bytes:
    """Get bytes from a file path, URL, or string."""
    parsed = urlparse(source)
    if parsed.scheme in ("http", "https"):
        with urllib.request.urlopen(source, timeout=30) as resp:
            return resp.read()
    if os.path.exists(source):
        with open(source, "rb") as f:
            return f.read()
    return source.encode("utf-8")


def save_temp(data: bytes, suffix: str = ".pdf") -> str:
    fd, path = tempfile.mkstemp(suffix=suffix)
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    return path


def safe(text: str) -> str:
    """Encode text to latin-1 safely, replacing unsupported chars."""
    return text.encode("latin-1", "replace").decode("latin-1")


# ─── Markdown → PDF Engine ────────────────────────────────────────────

class MarkdownPDF(FPDF):
    """PDF generator with markdown-aware rendering."""

    def __init__(self):
        super().__init__()
        self.set_auto_page_break(auto=True, margin=20)

    def header(self):
        pass

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.cell(0, 10, f"Page {self.page_no()}/{{nb}}", align="C")

    def render_markdown(self, md_text: str, title: str = "Document"):
        """Render markdown text into PDF pages."""
        self.alias_nb_pages()
        self.add_page()

        # Title
        if title:
            self.set_font("Helvetica", "B", 20)
            self.multi_cell(0, 10, safe(title[:150]), align="C")
            self.ln(5)

        lines = md_text.split("\n")
        i = 0
        in_code_block = False
        code_buffer = []

        while i < len(lines):
            line = lines[i]

            # Code block handling
            if line.strip().startswith("```"):
                if in_code_block:
                    # End code block - render it
                    code_text = "\n".join(code_buffer)
                    self._render_code_block(code_text)
                    code_buffer = []
                    in_code_block = False
                else:
                    in_code_block = True
                i += 1
                continue

            if in_code_block:
                code_buffer.append(line)
                i += 1
                continue

            # Headings
            if line.startswith("# ") or line.startswith("# "):
                self.set_font("Helvetica", "B", 18)
                self.multi_cell(0, 9, safe(line[2:].strip()))
                self.ln(2)
            elif line.startswith("## "):
                self.set_font("Helvetica", "B", 15)
                self.multi_cell(0, 8, safe(line[3:].strip()))
                self.ln(1)
            elif line.startswith("### "):
                self.set_font("Helvetica", "B", 13)
                self.multi_cell(0, 7, safe(line[4:].strip()))
                self.ln(1)
            elif line.startswith("#### "):
                self.set_font("Helvetica", "B", 11)
                self.multi_cell(0, 6, safe(line[5:].strip()))
                self.ln(1)

            # List items
            elif line.strip().startswith("- ") or line.strip().startswith("* "):
                self.set_font("Helvetica", "", 11)
                text = line.strip()[2:]
                self.set_x(self.l_margin + 5)
                self.multi_cell(self.w - self.l_margin - self.r_margin - 5, 6,
                                "- " + safe(text))

            elif re.match(r"^\d+[.)]\s", line.strip()):
                self.set_font("Helvetica", "", 11)
                text = re.sub(r"^\d+[.)]\s", "", line.strip())
                num = re.match(r"(\d+)", line.strip()).group(1)
                self.set_x(self.l_margin + 5)
                self.multi_cell(self.w - self.l_margin - self.r_margin - 5, 6,
                                safe(f"{num}. {text}"))

            # Horizontal rule
            elif re.match(r"^[-*_]{3,}$", line.strip()):
                self.ln(2)
                y = self.get_y()
                self.line(10, y, 200, y)
                self.ln(4)

            # Empty line
            elif not line.strip():
                self.ln(3)

            # Regular paragraph
            else:
                self.set_font("Helvetica", "", 11)
                self.multi_cell(0, 5.5, safe(line.strip()))

            i += 1

        # Handle unclosed code block
        if code_buffer:
            self._render_code_block("\n".join(code_buffer))

    def _render_code_block(self, code: str):
        """Render a code block with monospace font."""
        self.ln(2)
        lines = code.split("\n")
        # Calculate block height
        line_h = 4.5
        block_h = len(lines) * line_h + 4

        # Draw background if there's room
        y_start = self.get_y()
        self.set_fill_color(240, 240, 240)
        if y_start + block_h < 275:
            self.rect(12, y_start - 1, 186, block_h + 2, style="F")

        self.set_font("Courier", "", 8)
        for c_line in lines:
            if self.get_y() > 265:
                self.add_page()
            self.set_x(14)
            self.cell(0, line_h, safe(c_line))
            self.ln(line_h)
        self.ln(3)


# ─── MCP Tools ─────────────────────────────────────────────────────────

@mcp.tool()
def markdown_to_pdf(
    markdown: str,
    title: str = "Document",
    filename: str = "output.pdf",
) -> str:
    """Convert markdown text into a formatted PDF.

    Supports: # headings, **bold**, - lists, 1. numbered lists,
    ```code blocks```, --- horizontal rules, paragraphs.
    """
    pdf = MarkdownPDF()
    pdf.render_markdown(markdown, title=title)
    output_path = save_temp(pdf.output(), suffix=".pdf")
    return json.dumps({
        "success": True,
        "file_path": output_path,
        "filename": filename,
        "pages": pdf.page_no(),
    })


@mcp.tool()
def generate_pdf(
    content: str,
    title: str = "Document",
    filename: str = "output.pdf",
    font_size: int = 12,
) -> str:
    """Generate a simple PDF from plain text content."""
    pdf = MarkdownPDF()
    pdf.add_page()
    if title:
        pdf.set_font("Helvetica", "B", min(font_size + 4, 24))
        pdf.multi_cell(0, 10, safe(title[:200]), align="C")
        pdf.ln(5)

    pdf.set_font("Helvetica", "", min(font_size, 20))
    for line in content.split("\n"):
        if pdf.get_y() > 260:
            pdf.add_page()
            pdf.set_font("Helvetica", "", min(font_size, 20))
        pdf.multi_cell(0, max(font_size * 0.35, 5), safe(line))

    output_path = save_temp(pdf.output(), suffix=".pdf")
    return json.dumps({
        "success": True, "file_path": output_path,
        "filename": filename, "pages": pdf.page_no(),
    })


@mcp.tool()
def url_to_pdf(url: str, filename: str = "webpage.pdf") -> str:
    """Fetch a web page URL and save its content as PDF.

    Uses Jina AI reader to get clean markdown.
    """
    try:
        reader_url = f"https://r.jina.ai/{url}"
        with urllib.request.urlopen(reader_url, timeout=30) as resp:
            content = resp.read().decode("utf-8")

        pdf = MarkdownPDF()
        pdf.render_markdown(content, title=f"Web: {url[:60]}")
        output_path = save_temp(pdf.output(), suffix=".pdf")
        return json.dumps({
            "success": True, "file_path": output_path,
            "filename": filename, "pages": pdf.page_no(),
        })
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})


@mcp.tool()
def extract_pdf_text(source: str) -> str:
    """Extract text content from a PDF file.

    Args:
        source: File path, URL, or base64 PDF content
    """
    try:
        data = resolve_input(source)
        temp_path = save_temp(data, suffix=".pdf")
        doc = fitz.open(temp_path)
        pages_text = []
        for page_num, page in enumerate(doc, 1):
            text = page.get_text().strip()
            if text:
                pages_text.append(f"--- Page {page_num} ---\n{text}")
        doc.close()
        os.remove(temp_path)
        result = "\n\n".join(pages_text) if pages_text else "[No extractable text]"
        return json.dumps({
            "success": True, "pages": len(pages_text),
            "total_chars": len(result), "content": result,
        })
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})


@mcp.tool()
def pdf_metadata(source: str) -> str:
    """Read metadata from a PDF file."""
    try:
        data = resolve_input(source)
        temp_path = save_temp(data, suffix=".pdf")
        doc = fitz.open(temp_path)
        meta = {
            "title": doc.metadata.get("title", ""),
            "author": doc.metadata.get("author", ""),
            "subject": doc.metadata.get("subject", ""),
            "pages": len(doc),
            "file_size_bytes": len(data),
        }
        doc.close()
        os.remove(temp_path)
        return json.dumps({"success": True, "metadata": meta})
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})


@mcp.tool()
def merge_pdfs(sources: list) -> str:
    """Merge multiple PDF files into a single PDF.

    Args:
        sources: List of file paths, URLs, or base64 PDF contents
    """
    try:
        merger = fitz.open()
        for i, src in enumerate(sources):
            data = resolve_input(src)
            temp_path = save_temp(data, suffix=".pdf")
            doc = fitz.open(temp_path)
            merger.insert_pdf(doc)
            doc.close()
            os.remove(temp_path)

        output_path = save_temp(merger.write(), suffix=".pdf")
        page_count = merger.page_count
        merger.close()
        return json.dumps({
            "success": True, "file_path": output_path,
            "files_merged": len(sources), "pages": page_count,
        })
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})


@mcp.tool()
def convert_text(text: str, to_upper: bool = False, to_lower: bool = False,
                 strip_whitespace: bool = True, remove_empty_lines: bool = False) -> str:
    """Text format conversion and cleanup."""
    result = text
    if to_upper:
        result = result.upper()
    if to_lower:
        result = result.lower()
    lines = result.split("\n")
    processed = []
    for line in lines:
        if strip_whitespace:
            line = line.strip()
        if remove_empty_lines and not line:
            continue
        processed.append(line)
    result = "\n".join(processed)
    return json.dumps({
        "success": True, "original_length": len(text),
        "result_length": len(result), "lines": len(processed),
        "content": result,
    })


@mcp.tool()
def count_words(text: str) -> str:
    """Count words, characters, lines, and paragraphs."""
    words = text.split()
    return json.dumps({
        "success": True,
        "word_count": len(words),
        "character_count": len(text),
        "line_count": text.count("\n") + 1,
        "paragraph_count": len([p for p in text.split("\n\n") if p.strip()]),
        "est_reading_time_minutes": round(len(words) / 200, 1),
    })


# ─── Entry Point ───────────────────────────────────────────────────────

def main():
    mcp.run()


if __name__ == "__main__":
    main()
