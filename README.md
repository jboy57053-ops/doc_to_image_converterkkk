# Document to Image Converter (PDF & PowerPoint)

A lightweight CLI tool to batch-convert PDF documents and PowerPoint presentations (`.ppt`, `.pptx`) into high-resolution PNG or JPG images.

## Prerequisites

1. **Python 3.9+**
2. **LibreOffice** *(Required only if converting `.ppt` or `.pptx` files)*:
   - **Ubuntu/Debian:** `sudo apt install libreoffice`
   - **macOS:** `brew install --cask libreoffice`
   - **Windows:** Download from [libreoffice.org](https://www.libreoffice.org/) and add the installation folder to your system `PATH`.

## Installation

```bash
git clone [https://github.com/yourusername/doc-to-image-converter.git](https://github.com/yourusername/doc-to-image-converter.git)
cd doc-to-image-converter
pip install -r requirements.txt
