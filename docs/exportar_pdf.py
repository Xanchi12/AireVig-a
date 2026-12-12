"""Exporta los guiones en Markdown a PDF usando Chrome/Edge en modo headless.

Uso:
    .venv\\Scripts\\python.exe docs\\exportar_pdf.py

Genera en docs/:
    guion_video_tecnico.pdf
    guion_video_marketing.pdf
    checklist_grabacion.pdf
"""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import markdown

BASE = Path(__file__).resolve().parent
DOCUMENTOS = [
    "guion_video_tecnico.md",
    "guion_video_marketing.md",
    "checklist_grabacion.md",
]

NAVEGADORES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
]

CSS = """
@page {
  size: A4;
  margin: 18mm 16mm 20mm 16mm;
}

* { box-sizing: border-box; }

body {
  font-family: "Segoe UI", Calibri, Arial, sans-serif;
  font-size: 10.5pt;
  line-height: 1.5;
  color: #1f2937;
  margin: 0;
}

h1 {
  font-size: 24pt;
  line-height: 1.15;
  color: #0f766e;
  margin: 0 0 4pt;
  padding-bottom: 8pt;
  border-bottom: 3px solid #0d9488;
}

h1 + p {
  font-size: 11pt;
  color: #374151;
}

h2 {
  font-size: 15pt;
  color: #0f766e;
  margin: 0 0 8pt;
  padding: 6pt 0 6pt 10pt;
  border-left: 5px solid #0d9488;
  background: #f0fdfa;
  page-break-before: always;
  page-break-after: avoid;
}

h2:first-of-type { page-break-before: auto; }

h3 {
  font-size: 12.5pt;
  color: #115e59;
  margin: 14pt 0 6pt;
  page-break-after: avoid;
}

p { margin: 0 0 7pt; }

strong { color: #111827; }

a { color: #0f766e; text-decoration: none; }

ul, ol { margin: 0 0 8pt; padding-left: 20pt; }

li { margin-bottom: 3pt; }

hr {
  border: none;
  border-top: 1px solid #e5e7eb;
  margin: 12pt 0;
}

blockquote {
  margin: 10pt 0;
  padding: 8pt 12pt;
  background: #ecfdf5;
  border-left: 4px solid #0d9488;
  color: #134e4a;
  page-break-inside: avoid;
}

blockquote p { margin: 0; }

table {
  width: 100%;
  border-collapse: collapse;
  margin: 8pt 0 12pt;
  font-size: 9pt;
  page-break-inside: auto;
}

thead { display: table-header-group; }

tr { page-break-inside: avoid; }

th {
  background: #0d9488;
  color: #ffffff;
  text-align: left;
  padding: 6pt 7pt;
  border: 1px solid #0f766e;
}

td {
  padding: 5pt 7pt;
  border: 1px solid #d1d5db;
  vertical-align: top;
}

tbody tr:nth-child(even) { background: #f8fafc; }

code {
  font-family: Consolas, "Courier New", monospace;
  font-size: 9pt;
  background: #f3f4f6;
  color: #b91c1c;
  padding: 1pt 4pt;
  border-radius: 3px;
}

pre {
  background: #0f172a;
  color: #e2e8f0;
  padding: 9pt 11pt;
  border-radius: 6px;
  margin: 8pt 0 12pt;
  white-space: pre-wrap;
  word-break: break-word;
  page-break-inside: avoid;
}

pre code {
  background: transparent;
  color: inherit;
  padding: 0;
  font-size: 8.5pt;
  line-height: 1.4;
}

em { color: #374151; }
"""


def buscar_navegador() -> Path:
    for ruta in NAVEGADORES:
        if ruta.exists():
            return ruta
    raise SystemExit("No se encontró Chrome ni Edge para generar los PDF.")


def exportar(md: Path, navegador: Path) -> Path:
    cuerpo = markdown.markdown(
        md.read_text(encoding="utf-8"),
        extensions=["tables", "fenced_code", "sane_lists", "attr_list"],
    )
    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>{md.stem}</title>
<style>{CSS}</style>
</head>
<body>
{cuerpo}
</body>
</html>
"""
    html_tmp = md.with_suffix(".html")
    html_tmp.write_text(html, encoding="utf-8")

    pdf = md.with_suffix(".pdf")
    with tempfile.TemporaryDirectory() as perfil:
        subprocess.run(
            [
                str(navegador),
                "--headless=new",
                "--disable-gpu",
                "--no-first-run",
                "--no-default-browser-check",
                f"--user-data-dir={perfil}",
                "--virtual-time-budget=5000",
                "--no-pdf-header-footer",
                f"--print-to-pdf={pdf}",
                html_tmp.as_uri(),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    html_tmp.unlink(missing_ok=True)
    return pdf


def main() -> None:
    navegador = buscar_navegador()
    print(f"Navegador: {navegador}")
    for nombre in DOCUMENTOS:
        md = BASE / nombre
        if not md.exists():
            print(f"  AVISO: no existe {md}")
            continue
        pdf = exportar(md, navegador)
        print(f"  {pdf.name}: {pdf.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
