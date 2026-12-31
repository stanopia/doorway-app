from doorway.lists import parse


def names(text):
    return [(b["name"], b["website"]) for b in parse(text)]


def test_plain_lines_in_any_shape():
    assert names("Calloway Bakery, calloway.example\nhttps://www.ortega-roofing.example/home\nTilda's Tailoring\n\n"
                 "bluebird.example\tBluebird Dental") == [
        ("Calloway Bakery", "calloway.example"), ("Ortega Roofing", "https://www.ortega-roofing.example/home"),
        ("Tilda's Tailoring", ""), ("Bluebird Dental", "bluebird.example")]


def test_a_spreadsheet_with_column_names():
    rows = parse('\ufeffCategory,Business Name,Google Reviews,URL,Years\nFood,"Calloway, Inc","1,204",calloway.example,41\n')
    assert rows == [{"name": "Calloway, Inc", "website": "calloway.example", "trade": "Food", "reviews": 1204, "years": 41}]


def test_nothing_and_too_much():
    assert parse("  \n ") == [] and len(parse("shop\n" * 500)) == 500  # the app says what it leaves out
