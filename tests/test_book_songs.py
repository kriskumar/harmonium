"""The bhajans on the Learn tab."""
import re
from fractions import Fraction
from pathlib import Path

import pytest

SONGS = {  # name: (counts in a bar, bars, the raga it suggests)
    "Kalyana Rama Ananda Rama": (8, 10, "Malkauns"),
    "Adi Poojya Deva Gajanana": (8, 10, "Patdeep"),
    "Allah Tum Ho Eshwar Tum Ho": (8, 20, "Asavari thaat"),
    "Ganesha Sharanam": (8, 16, ""),
    "Manasa Bhajore Guru Charanam": (4, 32, ""),
}


def choose(page, name):
    page.evaluate("location.hash='#learn'")
    page.select_option("#lesson", label=name + " (bhajan)")


@pytest.mark.parametrize("name", SONGS)
def test_song_is_on_the_learn_tab_with_only_its_raga_under_it(page, name):
    choose(page, name)
    raga = SONGS[name][2]
    assert page.text_content("#tip") == (f"For its raga, choose {raga}." if raga else "")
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


@pytest.mark.parametrize("file", ["index.html", "README.md"])
def test_nothing_is_credited(file):
    text = (Path(__file__).parent.parent / file).read_text()
    found = re.findall(r"sai ?rhythms|sairhythms|sathyasai\.org|sai samarpan|canto devozionale|mother sai pub|gift of love|don ali|college boys|"
                       r"gbajpai|dio_333|sankalp|luckylittleraven|freesound|sonic pi|\bCC0\b|lockett|gandharv|raganet|university of washington|"
                       r"wikipedia|the book|chord book|in the book", text, re.I)
    assert found == []
