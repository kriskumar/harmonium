"""The video tour at the top of the Help tab."""
import json

from conftest import ROOT

CHAPTERS = json.loads((ROOT / "docs/tour_chapters.json").read_text())


def help_tab(page):
    page.click("#tabHelp")
    page.wait_for_function("n=>document.querySelectorAll('#chapters button').length===n", arg=len(CHAPTERS))


def test_the_video_comes_first_with_captions_and_every_chapter(page):
    help_tab(page)
    assert page.evaluate("document.querySelector('#guide').firstElementChild.contains(document.querySelector('#tour'))")
    assert page.get_attribute("#tour track", "src") == "docs/tour.vtt"
    assert page.locator("#chapters button b").all_text_contents() == [c["name"] for c in CHAPTERS]


def test_the_video_is_not_downloaded_until_it_is_played(page):
    asked = []
    page.on("request", lambda r: asked.append(r.url))
    help_tab(page)
    page.wait_for_timeout(300)
    assert not [u for u in asked if u.endswith(".mp4")]


def test_a_chapter_plays_from_its_start_and_is_marked(page):
    help_tab(page)
    page.locator("#chapters button").nth(3).click()
    page.wait_for_function("t=>{const v=document.querySelector('#tour');return !v.paused&&v.currentTime>t}", arg=CHAPTERS[3]["start"])
    page.wait_for_function("document.querySelector('#chapters [aria-current=true] b')?.textContent===" + json.dumps(CHAPTERS[3]["name"]))


def test_playing_the_video_stops_the_music_and_leaving_help_pauses_it(page):
    page.click("#playing [data-back=tabla]")
    help_tab(page)
    page.locator("#chapters button").nth(1).click()
    page.wait_for_function("!document.querySelector('#tour').paused")
    page.wait_for_function("document.querySelector('[data-back=tabla]').getAttribute('aria-pressed')==='false'")
    page.click("#tabPlay")
    page.wait_for_function("document.querySelector('#tour').paused")


def test_it_fits_a_phone(page):
    page.set_viewport_size({"width": 375, "height": 700})
    help_tab(page)
    assert page.evaluate("document.documentElement.scrollWidth") <= 375
    video, chapters = page.locator("#tour").bounding_box(), page.locator("#chapters").bounding_box()
    assert chapters["y"] >= video["y"] + video["height"]
    assert min(b["height"] for b in (x.bounding_box() for x in page.locator("#chapters button").all())) >= 44


def test_the_video_plays_in_the_installed_app(browser, base):
    """The offline helper cannot store part of a file, so it must leave the video alone."""
    ctx = browser.new_context()
    pg = ctx.new_page()
    pg.goto(base)
    pg.evaluate("navigator.serviceWorker.ready.then(()=>0)")
    pg.reload()
    pg.wait_for_function("navigator.serviceWorker.controller")
    help_tab(pg)
    pg.locator("#chapters button").nth(2).click()
    pg.wait_for_function("t=>{const v=document.querySelector('#tour');return v.readyState>2&&v.currentTime>t+.3}", arg=CHAPTERS[2]["start"], timeout=6000)
    ctx.close()
