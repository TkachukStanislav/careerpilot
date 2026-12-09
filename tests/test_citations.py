from app.citations import cited_numbers


def test_single_citation():
    assert cited_numbers("Так [1].") == {1}


def test_several_numbers_in_one_bracket():
    assert cited_numbers("Yes [1, 2].") == {1, 2}


def test_no_citations():
    assert cited_numbers("У документах цього нема") == set()