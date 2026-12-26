"""Playlists: an ordered list of saved setups, stepped through with Next and Previous."""
import pytest
from test_presets import keep, load, patch, saved


@pytest.fixture
def three(page):
    """Setups A, B, C with Sa on C, D and E, all in the playlist Sunday."""
    for name, sa in [("A", "0"), ("B", "2"), ("C", "4")]:
        page.select_option("#sa", sa)
        keep(page, name)
    page.click("#playlistNew")
    page.fill("#playlistName", "Sunday")
    page.click("#playlistForm .go")
    for name in "ABC":
        page.select_option("#listPick", label=name)
        page.click("#listAdd")
    return page


def names(page):
    return page.locator("#listItems [data-do=load]").all_text_contents()


def step(page, *moves):
    out = []
    for m in moves:
        page.click("#list" + m)
        out.append(page.input_value("#sa"))
    return out


def test_next_and_previous_load_in_order(three):
    page = three
    assert names(page) == ["A", "B", "C"]
    assert page.is_disabled("#listPrev")
    assert step(page, "Next", "Next", "Next", "Prev") == ["0", "2", "4", "2"]
    assert page.locator("#listItems [aria-current=true]").text_content() == "B"
    assert page.text_content("#playlistSays") == "2 of 3: B"
    page.click("#listNext")
    assert page.is_disabled("#listNext")


def test_tap_an_item_to_load_it_and_go_on_from_there(three):
    three.click("#listItems li:nth-child(2) [data-do=load]")
    assert three.input_value("#sa") == "2"
    assert step(three, "Next") == ["4"]


def test_reorder_and_remove_keep_the_place(three):
    page = three
    step(page, "Next", "Next")                       # on B
    page.click("#listItems li:nth-child(3) [data-do=up]")
    assert names(page) == ["A", "C", "B"]
    assert page.locator("#listItems [aria-current=true]").text_content() == "B"
    page.click("#listItems li:nth-child(1) [data-do=down]")
    assert names(page) == ["C", "A", "B"]
    page.click("#listItems li:nth-child(1) [data-do=remove]")
    assert names(page) == ["A", "B"]
    assert page.locator("#listItems [aria-current=true]").text_content() == "B"
    page.click("#listItems li:nth-child(1) [data-do=remove]")
    page.click("#listItems li:nth-child(1) [data-do=remove]")
    assert page.is_disabled("#listNext") and page.is_disabled("#listPrev")


def test_removing_the_current_one_makes_next_the_one_after(three):
    step(three, "Next", "Next")
    three.click("#listItems li:nth-child(2) [data-do=remove]")
    assert step(three, "Next") == ["4"]


def test_renamed_and_deleted_setups(three):
    page = three
    page.select_option("#preset", label="B")
    page.click("#presetRename")
    page.fill("#presetName", "<i>B2")
    page.click("#presetForm .go")
    assert names(page) == ["A", "<i>B2", "C"]
    page.click("#presetDelete")
    page.click("#presetDelete")
    assert names(page) == ["A", "C"]


def test_place_survives_a_reload_and_loading_leaves_lists_alone(three):
    step(three, "Next", "Next")
    three.reload()
    assert names(three) == ["A", "B", "C"]
    load(three, "A")
    assert names(three) == ["A", "B", "C"]
    assert step(three, "Next") == ["4"]
    assert not {"playlists", "playlist"} & set(saved(three)["presets"][0]["s"])


def test_damaged_lists_are_repaired(page):
    keep(page, "A")
    patch(page, playlists=[None, {"id": 1, "name": "Odd", "items": [1, 99, None], "at": "x"}, {"id": 2, "name": "Empty"}])
    assert names(page) == ["A"]
    assert page.locator("#playlist option").count() == 2
    assert len(step(page, "Next")) == 1
