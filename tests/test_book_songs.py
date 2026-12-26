"""Bhajans from Sai Rhythms sheet music and the book 'The Gift of Love and Song'."""
import re
from fractions import Fraction
from pathlib import Path

import pytest

SAI, BOOK = "Sai Rhythms", "The Gift of Love and Song"
SONGS = {  # name: (counts in a bar, bars, where it is from, more words in the credit)
    "Kalyana Rama Ananda Rama": (8, 10, SAI, "vol. 6, p. 77"),
    "Adi Poojya Deva Gajanana": (8, 10, SAI, "vol. 1, p. 59"),
    "Allah Tum Ho Eshwar Tum Ho": (8, 20, SAI, "vol. 3, p. 87"),
    "Ganesha Sharanam": (8, 16, BOOK, "Don Ali"),
    "Manasa Bhajore Guru Charanam": (4, 32, BOOK, "college boys"),
}


def choose(page, name):
    page.evaluate("location.hash='#learn'")
    page.select_option("#lesson", label=name + " (bhajan)")


@pytest.mark.parametrize("name", SONGS)
def test_song_is_on_the_learn_tab_with_its_credit(page, name):
    choose(page, name)
    credit = page.text_content("#credit")
    assert SONGS[name][2] in credit and SONGS[name][3] in credit
    assert page.locator("#tune li.words").count() >= 5
    assert "NaN" not in page.text_content("#tune") and "undefined" not in page.text_content("#tune")


@pytest.mark.parametrize("name", SONGS)
def test_every_bar_adds_up(name):
    src = (Path(__file__).parent.parent / "index.html").read_text()
    block = re.search(r"(?:^|`)" + name + r"\|.*?(?=\n\n|`)", src, re.M | re.S)[0].split("\n")[1:]
    bars = [b for line in block for b in line.split(" = ")[1].split(" | ")]
    sums = [sum(Fraction(n.partition(":")[2] or 1) for n in b.split()) for b in bars]
    assert sums == [SONGS[name][0]] * SONGS[name][1]


def test_opening_notes(page):
    choose(page, "Kalyana Rama Ananda Rama")
    first = page.locator("#tune li:not(.words)").all_text_contents()[:5]
    assert first == ["S", "d", "d", "m", "g"]


def test_a_song_that_starts_with_a_rest_waits_for_it(page):
    """Ganesha Sharanam starts half a beat after sam, so with the tabla on, its first note falls between two strokes of the count."""
    choose(page, "Ganesha Sharanam")
    page.evaluate("""()=>{window.t=[];const o=new MutationObserver(()=>{const n=performance.now(),b=document.querySelector('#beats i.on small')?.textContent,
      l=[...document.querySelectorAll('#tune li:not(.words)')].findIndex(x=>x.classList.contains('on'));t.push([n,b,l])});
      o.observe(document.body,{subtree:true,attributes:true,attributeFilter:['class']})}""")
    page.evaluate("document.querySelector('[data-start=tabla]').click()")
    page.click("#hear")
    page.wait_for_function("t.some(x=>x[2]===0)")
    page.wait_for_function("t.some(x=>x[2]===3)")
    beats = page.evaluate("[0,1,2,3].map(k=>t.filter(x=>x[2]===k).at(-1)[1])")
    assert beats == ["2", "3", "4", "5"]


def test_a_sai_rhythms_song_links_to_its_page(page):
    choose(page, "Kalyana Rama Ananda Rama")
    assert page.get_attribute("#credit a", "href") == "https://sairhythms.sathyasai.org/song/kalyana-rama-ananda-rama"
