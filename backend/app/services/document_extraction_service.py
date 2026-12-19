from io import BytesIO

from pypdf import PdfReader


def extract_text(
    filename: str,
    file_content: bytes,
) -> list[dict]:

    if filename.lower().endswith(".txt"):
        text = file_content.decode("utf-8-sig")

        return [
            {
                "page": 1,
                "text": text,
            }
        ]

    if filename.lower().endswith(".pdf"):
        reader = PdfReader(BytesIO(file_content))

        if reader.is_encrypted:
            raise ValueError("Encrypted PDFs are not supported")

        pages = []

        for page_number, page in enumerate(reader.pages, start=1):
            pages.append(
                {
                    "page": page_number,
                    "text": page.extract_text() or "",
                }
            )

        return pages

    raise ValueError("Unsupported file format")
