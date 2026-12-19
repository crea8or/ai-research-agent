from io import BytesIO

from pypdf import PdfReader


def extract_text(
    filename: str,
    file_content: bytes,
) -> list[dict]:

    if filename.lower().endswith(".txt"):
        try:
            text = file_content.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValueError("File is not valid UTF-8 text") from exc

        if "\x00" in text:
            raise ValueError("File does not appear to be a text document")

        return [
            {
                "page": 1,
                "text": text,
            }
        ]

    if filename.lower().endswith(".pdf"):
        if not file_content.startswith(b"%PDF-"):
            raise ValueError("File content is not a valid PDF")

        try:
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
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError("Unable to read PDF") from exc

        return pages

    raise ValueError("Unsupported file format")
