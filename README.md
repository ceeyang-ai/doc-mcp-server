# Doc MCP Server

A Model Context Protocol (MCP) server for document processing — PDF generation, text extraction, and text conversion.

## Quick Start

```bash
# Install from PyPI
pip install doc-mcp-server

# Run as MCP server
doc-mcp-server
```

## Usage with Hermes Agent

Add to `~/.hermes/config.yaml`:

```yaml
mcp_servers:
  doc:
    command: "doc-mcp-server"
```

Restart Hermes, then use tools with `mcp_doc_` prefix:
- `mcp_doc_generate_pdf` — Create PDFs from text
- `mcp_doc_extract_pdf_text` — Extract text from PDFs
- `mcp_doc_pdf_metadata` — Read PDF metadata
- `mcp_doc_convert_text` — Text format conversion
- `mcp_doc_count_words` — Text statistics

## Usage with Claude Code / Any MCP Client

```bash
# Direct stdio mode
doc-mcp-server
```

Or use with npx via direct execution:

```bash
npx -y doc-mcp-server
```

## Tools

### `generate_pdf`
Generate a PDF from text content.

Parameters:
- `content` (str, required) — Text content
- `title` (str, default: "Document") — Document title
- `filename` (str, default: "output.pdf") — Output filename
- `font_size` (int, default: 12) — Font size (8-24)

### `extract_pdf_text`
Extract text from a PDF file.

Parameters:
- `source` (str, required) — File path, URL, or base64 content

### `pdf_metadata`
Read PDF metadata (title, author, subject, pages).

Parameters:
- `source` (str, required) — File path, URL, or base64 content

### `convert_text`
Simple text format conversion and cleanup.

Parameters:
- `text` (str, required) — Input text
- `to_upper` (bool) — Convert to uppercase
- `to_lower` (bool) — Convert to lowercase
- `strip_whitespace` (bool, default: true) — Strip whitespace
- `remove_empty_lines` (bool) — Remove blank lines

### `count_words`
Count words, characters, lines, and paragraphs.

Parameters:
- `text` (str, required) — Input text

## Examples

```python
# Python
from doc_mcp_server import generate_pdf
import json

result = json.loads(generate_pdf(
    content="Hello, World!\n\nThis is a test document.",
    title="My Document"
))
print(f"PDF saved to: {result['file_path']}")
```

## Requirements

- Python 3.10+
- Dependencies: fpdf2, pymupdf, mcp

## Developer

```
pip install -e .
python3 -c "from doc_mcp_server import generate_pdf; print(generate_pdf('test', 'Test'))"
```
