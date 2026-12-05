import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path
import fitz  # PyMuPDF


def parse_page_selection(spec: str | None, total_pages: int) -> set[int]:
    """Converts a 1-based page string like '1,2,4-6' into a 0-based page index set."""
    if not spec or not spec.strip():
        return set()

    selected = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start_s, end_s = part.split("-", 1)
            start = max(1, int(start_s.strip()))
            end = min(total_pages, int(end_s.strip()))
            for p in range(start, end + 1):
                selected.add(p - 1)
        else:
            p = int(part)
            if 1 <= p <= total_pages:
                selected.add(p - 1)
    return selected


def resolve_target_pages(
    total_pages: int,
    processed_spec: str | None = None,
    ignored_spec: str | None = None,
) -> list[int]:
    """Determines final 0-based page indices to render."""
    all_indices = set(range(total_pages))
    ignored = parse_page_selection(ignored_spec, total_pages)

    if processed_spec and processed_spec.strip():
        # Only selected pages are processed, minus any explicitly ignored pages
        targets = parse_page_selection(processed_spec, total_pages) - ignored
    else:
        # All pages except ignored ones
        targets = all_indices - ignored

    return sorted(targets)


def convert_pdf_to_images(
    pdf_path: Path,
    output_dir: Path,
    fmt: str = "png",
    dpi: int = 200,
    processed_spec: str | None = None,
    ignored_spec: str | None = None,
) -> list[Path]:
    """Converts selected pages of a PDF into images."""
    output_dir.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(pdf_path)
    saved_files = []

    target_pages = resolve_target_pages(len(doc), processed_spec, ignored_spec)
    zoom = dpi / 72.0
    matrix = fitz.Matrix(zoom, zoom)

    for page_num in target_pages:
        page = doc.load_page(page_num)
        pix = page.get_pixmap(matrix=matrix, alpha=False)
        output_file = output_dir / f"{pdf_path.stem}_page_{page_num + 1:03d}.{fmt.lower()}"
        pix.save(str(output_file))
        saved_files.append(output_file)

    doc.close()
    return saved_files


def convert_ppt_to_pdf(ppt_path: Path, temp_dir: Path) -> Path:
    """Converts PPT/PPTX to a temporary PDF using LibreOffice headless."""
    libreoffice_cmd = shutil.which("libreoffice") or shutil.which("soffice")
    if not libreoffice_cmd:
        raise EnvironmentError("LibreOffice is required to convert PowerPoint files.")

    cmd = [
        libreoffice_cmd,
        "--headless",
        "--convert-to",
        "pdf",
        "--outdir",
        str(temp_dir),
        str(ppt_path),
    ]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"LibreOffice conversion failed: {result.stderr}")

    pdf_path = temp_dir / f"{ppt_path.stem}.pdf"
    if not pdf_path.exists():
        raise FileNotFoundError(f"Expected converted PDF not found at {pdf_path}")
    return pdf_path


def process_file(
    input_path: Path,
    output_dir: Path,
    fmt: str = "png",
    dpi: int = 200,
    processed_spec: str | None = None,
    ignored_spec: str | None = None,
):
    ext = input_path.suffix.lower()

    if ext == ".pdf":
        images = convert_pdf_to_images(
            input_path, output_dir, fmt, dpi, processed_spec, ignored_spec
        )
    elif ext in {".ppt", ".pptx"}:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_pdf = convert_ppt_to_pdf(input_path, Path(temp_dir))
            images = convert_pdf_to_images(
                temp_pdf, output_dir, fmt, dpi, processed_spec, ignored_spec
            )
    else:
        print(f"Skipping unsupported file: {input_path.name}")
        return

    print(f"Saved {len(images)} image(s) to '{output_dir}/'")


def main():
    parser = argparse.ArgumentParser(
        description="Convert selected PDF pages or PowerPoint slides into images."
    )
    parser.add_argument("input", type=str, help="Path to PDF, PPT/PPTX, or directory.")
    parser.add_argument("-o", "--output", type=str, default="output_images", help="Output directory.")
    parser.add_argument("-f", "--format", type=str, choices=["png", "jpg", "jpeg"], default="png")
    parser.add_argument("--dpi", type=int, default=200)
    parser.add_argument(
        "--pages",
        type=str,
        default=None,
        help="Only process these pages/slides (e.g. '1,3,5-7').",
    )
    parser.add_argument(
        "--ignore",
        type=str,
        default=None,
        help="Ignore these pages/slides during processing (e.g. '2,4').",
    )

    args = parser.parse_args()
    input_path = Path(args.input)
    output_dir = Path(args.output)

    if not input_path.exists():
        print(f"Error: Path '{input_path}' does not exist.")
        return

    if input_path.is_file():
        process_file(
            input_path, output_dir, args.format, args.dpi, args.pages, args.ignore
        )
    elif input_path.is_dir():
        supported_exts = {".pdf", ".ppt", ".pptx"}
        for file in input_path.iterdir():
            if file.suffix.lower() in supported_exts:
                process_file(
                    file, output_dir / file.stem, args.format, args.dpi, args.pages, args.ignore
                )


if __name__ == "__main__":
    main()
