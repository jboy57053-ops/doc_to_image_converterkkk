import io
import tempfile
import zipfile
from pathlib import Path
import fitz  # PyMuPDF
import streamlit as st
from converter import convert_ppt_to_pdf, resolve_target_pages

st.set_page_config(page_title="Slide & Page Selector", layout="wide")
st.title("PDF & PowerPoint Slide/Page Selector")

uploaded_file = st.file_uploader(
    "Upload a PDF or PowerPoint file",
    type=["pdf", "ppt", "pptx"],
)

if uploaded_file is not None:
    suffix = Path(uploaded_file.name).suffix.lower()

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        raw_file = tmp_path / uploaded_file.name
        raw_file.write_bytes(uploaded_file.getvalue())

        if suffix == ".pdf":
            pdf_path = raw_file
        else:
            with st.spinner("Converting presentation to PDF for preview..."):
                pdf_path = convert_ppt_to_pdf(raw_file, tmp_path)

        doc = fitz.open(pdf_path)
        total_pages = len(doc)

        # Initialize selection state per uploaded file
        state_key = f"selected_{uploaded_file.name}_{total_pages}"
        if state_key not in st.session_state:
            st.session_state[state_key] = set(range(total_pages))

        if "selection_mode" not in st.session_state:
            st.session_state.selection_mode = "process_selected"

        st.subheader("Selection Controls")
        col1, col2, col3 = st.columns(3)

        with col1:
            if st.button("Select Procesed Slides/Pages", use_container_width=True):
                st.session_state.selection_mode = "process_selected"

        with col2:
            if st.button("Select Ignored Slides/Pages", use_container_width=True):
                st.session_state.selection_mode = "ignore_selected"

        with col3:
            if st.button("Select All", use_container_width=True):
                st.session_state[state_key] = set(range(total_pages))
                st.session_state.selection_mode = "process_selected"
                st.rerun()

        mode_label = (
            "Mode: **Select Procesed Slides/Pages** (checked pages will be converted; unchecked skipped)"
            if st.session_state.selection_mode == "process_selected"
            else "Mode: **Select Ignored Slides/Pages** (checked pages will be ignored; unchecked converted)"
        )
        st.info(mode_label)

        # Render page thumbnails and checkboxes
        cols = st.columns(4)
        updated_selection = set()

        for i in range(total_pages):
            page = doc.load_page(i)
            thumb = page.get_pixmap(matrix=fitz.Matrix(0.5, 0.5), alpha=False)
            img_bytes = thumb.tobytes("png")

            with cols[i % 4]:
                st.image(img_bytes, caption=f"Page / Slide {i + 1}", use_container_width=True)
                is_checked = st.checkbox(
                    f"Page {i + 1}",
                    value=(i in st.session_state[state_key]),
                    key=f"chk_{state_key}_{i}",
                )
                if is_checked:
                    updated_selection.add(i)

        st.session_state[state_key] = updated_selection

        # Compute final pages to render based on active button mode
        checked_1based = ",".join(str(p + 1) for p in sorted(updated_selection))
        if st.session_state.selection_mode == "process_selected":
            final_indices = resolve_target_pages(total_pages, processed_spec=checked_1based)
        else:
            final_indices = resolve_target_pages(total_pages, ignored_spec=checked_1based)

        st.write(
            "Pages/Slides that will be converted: "
            + (", ".join(str(p + 1) for p in final_indices) if final_indices else "None")
        )

        fmt = st.selectbox("Output Format", ["png", "jpg"])
        dpi = st.slider("Resolution (DPI)", min_value=72, max_value=300, value=200, step=25)

        if st.button("Convert Selected Pages to Photos", type="primary") and final_indices:
            zip_buffer = io.BytesIO()
            zoom = dpi / 72.0
            matrix = fitz.Matrix(zoom, zoom)

            with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
                for idx in final_indices:
                    pix = doc.load_page(idx).get_pixmap(matrix=matrix, alpha=False)
                    ext = "jpg" if fmt == "jpg" else "png"
                    img_data = pix.tobytes(ext)
                    filename = f"{Path(uploaded_file.name).stem}_page_{idx + 1:03d}.{ext}"
                    zf.writestr(filename, img_data)

            zip_buffer.seek(0)
            st.download_button(
                label="Download Converted Photos (.ZIP)",
                data=zip_buffer,
                file_name=f"{Path(uploaded_file.name).stem}_converted_photos.zip",
                mime="application/zip",
            )

        doc.close()
