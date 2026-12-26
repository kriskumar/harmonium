"""The Chords tab: bhajans 9 to 38 of the chord book, moved to any Sa, stepped through or played along."""
import json

import pytest


@pytest.fixture
def tab(page, base):
    page.goto(base + "#chords")
    page.wait_for_selector("#sheet li")
    return page


def lit(page):
    return page.evaluate("[...document.querySelectorAll('#keys .on')].map(k=>+k.dataset.m)")


def names(page):
    return page.evaluate("[...document.querySelectorAll('#chordset button')].map(b=>b.firstChild.data)")


def test_there_are_thirty_bhajans_and_each_one_draws(tab):
    values = tab.evaluate("[...document.querySelector('#bhajan').options].map(o=>o.value)")
    assert values == [str(n) for n in range(9, 39)]
    for v in values:
        tab.select_option("#bhajan", v)
        assert tab.locator("#sheet li").count() >= 3
        assert names(tab)


def test_the_words_are_whole_around_the_chords(tab):
    words = "[...document.querySelectorAll('#sheet li')][0].querySelectorAll('.word')"
    assert tab.evaluate(f"[...{words}].map(w=>[...w.querySelectorAll('.bit>span:last-child')].map(x=>x.textContent).join('')).join(' ')") == "Anātha Bandho Sāī Prabho"


def test_the_books_key_gives_the_books_chords(tab):
    tab.click("#cbook")
    assert tab.input_value("#sa") == "10"
    assert names(tab) == ["A♯m", "F", "D♯m", "D♯dim", "F♯", "A♯"]
    tab.click("#cnext")
    assert sorted(m % 12 for m in lit(tab)) == [1, 5, 10]


def test_chords_follow_sa(tab):
    tab.select_option("#bhajan", "17")
    assert names(tab) == ["C", "F", "E", "G"]
    tab.select_option("#sa", "2")
    assert names(tab) == ["D", "G", "F♯", "A"]


def test_stepping_holds_one_chord_at_a_time(tab):
    tab.click("#cnext")
    assert lit(tab) == [55, 60, 63]
    tab.keyboard.press("ArrowRight")
    assert lit(tab) == [55, 59, 62]
    tab.click("#cback")
    assert lit(tab) == [55, 60, 63]
    tab.click("#quiet")
    assert lit(tab) == []


def test_tapping_a_chord_holds_it_and_tapping_again_stops_it(tab):
    b = tab.locator("#sheet button").nth(2)
    b.click()
    assert lit(tab) == [53, 56, 60]
    b.click()
    assert lit(tab) == []
    tab.locator("#chordset button").nth(1).click()
    assert lit(tab) == [55, 59, 62]


def test_fewer_chords_and_drone(tab):
    every = tab.locator("#sheet button").count()
    tab.select_option("#bset", "few")
    assert tab.locator("#sheet button").count() == every - 2   # the two bracketed chords
    tab.select_option("#bset", "drone")
    assert names(tab) == ["C5"]
    tab.click("#cnext")
    assert lit(tab) == [55, 60]
    tab.select_option("#bhajan", "16")                       # the book gives this one no drone
    assert tab.input_value("#bset") == "all"
    assert tab.locator("#bset option[value=drone]").is_disabled()


def test_triple_time_brings_dadra(tab):
    tab.select_option("#bhajan", "35")
    assert tab.input_value("#taal") == "Dadra"
    tab.select_option("#bhajan", "36")
    assert tab.input_value("#taal") == "Keherwa"


WATCH = """()=>{window.seen=[];let was='';const go=()=>{const k=[...document.querySelectorAll('#keys .on')].map(k=>k.dataset.m).join();
 if(k!==was){was=k;seen.push([performance.now(),k])}requestAnimationFrame(go)};go()}"""


@pytest.mark.parametrize("beat", [False, True])
def test_play_along_keeps_time_and_stops_at_the_end(tab, beat):
    tab.select_option("#bhajan", "11")                       # three lines
    tab.locator('.speed[data-speed="chords"] input').evaluate("e=>{e.value=480;e.dispatchEvent(new Event('input',{bubbles:true}))}")
    tab.select_option("#blen", "1")
    if beat:
        tab.click("#chording [data-back=tabla]")
    tab.evaluate(WATCH)
    tab.click("#cplay")
    tab.wait_for_function("document.querySelector('#cplay').textContent!=='Stop'", timeout=8000)
    seen = [s for s in tab.evaluate("seen") if s[1]]
    ends = tab.evaluate("seen.at(-1)")
    assert ends[1] == ""
    assert abs(ends[0] - seen[0][0] - 3000) < 150            # 24 beats at 480
    beats = [(t - seen[0][0]) / 125 for t, _ in seen]
    assert all(abs(b - round(b)) < .45 for b in beats), beats
    assert seen[0][1] == "55,60,64"


def test_changing_the_taal_or_sa_while_playing(tab):
    tab.click("#cplay")
    tab.wait_for_function("document.querySelectorAll('#keys .on').length>0")
    tab.evaluate("()=>{const t=document.querySelector('#taal');t.value='Teental';t.dispatchEvent(new Event('change',{bubbles:true}))}")
    assert tab.inner_text("#cplay") == "Stop"
    tab.select_option("#sa", "3")
    assert tab.inner_text("#cplay") == "Play the chords"
    assert lit(tab) == []


def test_a_chord_carries_on_when_the_tab_changes_and_the_choice_is_remembered(tab):
    tab.select_option("#bhajan", "20")
    tab.click("#cnext")
    was = lit(tab)
    tab.click("#tabBacking")
    assert lit(tab) == was
    tab.reload()
    assert json.loads(tab.evaluate("localStorage.harmonium"))["bhajan"] == 20
    tab.click("#tabChords")
    assert tab.input_value("#bhajan") == "20"


def test_the_whole_chord_shows_on_a_phone(tab):
    tab.set_viewport_size({"width": 390, "height": 844})
    tab.click("#cnext")
    assert tab.evaluate("""[...document.querySelectorAll('#keys .on')].every(k=>{const r=k.getBoundingClientRect(),b=document.querySelector('#keys').getBoundingClientRect();
      return r.left>=b.left-1&&r.right<=b.right+1&&r.width>0})""")
    assert tab.evaluate("document.documentElement.scrollWidth<=innerWidth")
