def clean_text(text: str) -> str:
    lines = [line.strip() for line in text.splitlines() if line.strip()]

    return "\n".join(lines)


def split_into_paragraphs(text: str) -> list[str]:
    """Split text into paragraphs based on double newlines."""
    return [paragraph.strip() for paragraph in text.split("\n\n") if paragraph.strip()]


def split_large_paragraph(
    paragraph: str,
    chunk_size: int,
    min_chunk_size: int = 100,
) -> list[str]:
    """Split a large paragraph into smaller chunks using sentence boundaries.

    Falls back to character-level splitting if sentences are too long.
    """
    if len(paragraph) <= chunk_size:
        return [paragraph]

    # Try sentence-based splitting first
    sentences = _split_into_sentences(paragraph)

    # If sentence splitting didn't produce multiple sentences (e.g., no punctuation),
    # fall back to character-level splitting immediately
    if len(sentences) <= 1:
        return _split_by_character_boundary(paragraph, chunk_size, min_chunk_size)

    chunks = []
    current = ""

    for sentence in sentences:
        # If adding this sentence would exceed chunk_size
        if current and len(current) + 1 + len(sentence) > chunk_size:
            # Save the current chunk
            if current:
                chunks.append(current.strip())
            current = sentence
        else:
            if current:
                current += " " + sentence
            else:
                current = sentence

        # If current chunk itself exceeds chunk_size (oversized sentence),
        # force-split it using character-level fallback
        if len(current) > chunk_size:
            # Character-level fallback for this oversized chunk
            # (works whether or not there are spaces)
            forced_chunks = _split_by_character_boundary(
                current, chunk_size, min_chunk_size
            )
            chunks.extend(forced_chunks)
            current = ""

    if current:
        chunks.append(current.strip())

    return chunks


def _split_into_sentences(paragraph: str) -> list[str]:
    """Split paragraph into sentences using common delimiters.

    Simple heuristic: split on . ! ? followed by space or end of string.
    """
    import re

    # Split on sentence-ending punctuation followed by space or end
    sentences = re.split(r"([.!?](?:\s+|$))", paragraph)

    # Reconstruct sentences from the split parts
    result = []
    i = 0
    while i < len(sentences):
        sentence = sentences[i].strip()
        if i + 1 < len(sentences):
            delimiter = sentences[i + 1]
            sentence += delimiter
            i += 2
        else:
            i += 1
        if sentence:
            result.append(sentence)

    # Filter out very short splits that aren't really sentences
    filtered = []
    for s in result:
        s = s.strip()
        if len(s) > 1:
            filtered.append(s)

    return filtered


def _split_by_character_boundary(
    text: str,
    chunk_size: int,
    min_chunk_size: int,
) -> list[str]:
    """Fallback character-level splitting for oversized sentences/paragraphs."""
    if not text:
        return []

    chunks = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))

        # Try to break at a space boundary
        if end < len(text):
            boundary = text.rfind(" ", start, end)
            if boundary > start:
                end = boundary

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        if end == len(text):
            break

        # Advance past this chunk, but ensure we make progress.
        # Use min_chunk_size as a minimum step, but at least 1 character.
        step = max(1, min_chunk_size)
        start = end - step
        # Guard against infinite loop if step >= end (e.g., min_chunk_size > chunk_size)
        if start >= end:
            start = end - 1
        if start < 0:
            start = 0

    return chunks


def create_chunks(
    paragraphs: list[str],
    chunk_size: int = 1000,
    overlap: int = 200,
    min_chunk_size: int = 100,
) -> list[str]:
    """Create chunks from paragraphs with paragraph-aware splitting.

    Splits large paragraphs into sentence-based chunks with fallback
    to character-level splitting for oversized sentences. Adds overlap
    between consecutive chunks.

    Args:
        paragraphs: List of paragraph texts to chunk.
        chunk_size: Maximum characters per chunk.
        overlap: Character overlap between consecutive chunks.
        min_chunk_size: Minimum chunk size before forcing a split.

    Returns:
        List of chunk strings.
    """

    chunks: list[str] = []
    current = ""
    current_index = 0

    for paragraph in paragraphs:
        if len(paragraph) > chunk_size:
            # Split large paragraphs first
            sub_chunks = split_large_paragraph(paragraph, chunk_size, min_chunk_size)

            # Add overlap to all but the first sub-chunk from this paragraph
            for i, sub_chunk in enumerate(sub_chunks):
                if i > 0 and current:
                    # Prepend overlap from previous chunk, ensuring total <= chunk_size
                    if len(current) >= overlap:
                        overlap_text = current[-overlap:]
                        overlap_len = len(overlap_text)
                        max_new_content = chunk_size - overlap_len - 1
                        if max_new_content > 0 and len(sub_chunk) > max_new_content:
                            sub_chunk = sub_chunk[:max_new_content]
                    else:
                        overlap_text = current
                    sub_chunk = overlap_text + " " + sub_chunk
                chunks.append(sub_chunk)
                current = sub_chunk
                current_index += 1
            # Reset current to avoid duplicate appending at the end
            # when this is the only/last paragraph
            current = ""
            continue

        # For normal paragraphs, build up with overlap logic
        candidate = f"{current}\n\n{paragraph}" if current else paragraph

        if len(candidate) <= chunk_size:
            current = candidate
        else:
            # Save the current chunk with overlap from previous
            if current and chunks:
                # Add overlap to this new chunk
                # Calculate overlap text and available space
                if len(current) >= overlap:
                    overlap_text = current[-overlap:]
                    overlap_len = len(overlap_text)
                else:
                    overlap_text = current
                    overlap_len = len(overlap_text)
                # Available space for new content after overlap
                max_new_content = chunk_size - overlap_len - 1
                if max_new_content > 0 and len(paragraph) > max_new_content:
                    paragraph = paragraph[:max_new_content]
                paragraph_with_overlap = overlap_text + " " + paragraph
                if len(paragraph_with_overlap) <= chunk_size:
                    current = paragraph_with_overlap
                else:
                    current = paragraph
            elif current:
                # First chunk, no previous overlap
                current = paragraph
            else:
                current = paragraph

            chunks.append(current)
            current = ""
            current_index += 1

    if current:
        chunks.append(current)

    return chunks


def split_text(
    text: str,
    chunk_size: int = 1000,
    overlap: int = 200,
) -> list[str]:
    """Legacy character-based text splitting for backward compatibility.

    Uses simple word-boundary splitting with overlap.
    """
    if chunk_size <= 0:
        raise ValueError("Chunk size must be positive")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("Invalid chunk overlap")

    text = clean_text(text)

    if not text:
        return []

    chunks = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))

        if end < len(text):
            boundary = text.rfind(" ", start, end)

            if boundary > start:
                end = boundary

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end == len(text):
            break

        start = end - overlap

    return chunks
