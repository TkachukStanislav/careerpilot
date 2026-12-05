from app.chunking import split_text


def test_short_text_is_one_chunk():
    assert split_text("hello", size=10, overlap=3) == ["hello"]


def test_long_text_is_split_with_overlap():
    chunks = split_text("ABCDEFGHIJKLMNOPQRSTUVWXYZ", size=10, overlap=3)
    assert chunks[0] == "ABCDEFGHIJ"
    assert chunks[1].startswith("HIJ")
    assert len(chunks) == 4


def test_empty_text_gives_no_chunks():
    assert split_text("") == []