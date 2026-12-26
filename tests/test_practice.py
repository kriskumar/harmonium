"""Large beat display, keeping the screen on, and the practice goal and history."""
import datetime
import json

import pytest

FAKE_LOCK = """
window.held=0;window.asked=0;
Object.defineProperty(navigator,'wakeLock',{value:{request:async()=>{
  asked++;await new Promise(r=>setTimeout(r,30));
  const l=new EventTarget();let live=true;held++;
  l.release=async()=>{await new Promise(r=>setTimeout(r,30));if(live){live=false;held--;l.dispatchEvent(new Event('release'))}};
  window.last=l;return l}}});
window.hide=h=>{Object.defineProperty(document,'hidden',{value:h,configurable:true});document.dispatchEvent(new Event('visibilitychange'))};
"""


def go(page, tab):
    page.evaluate("h=>{location.hash=h}", tab)


def settings(page, **kw):
    page.evaluate("s=>localStorage.setItem('harmonium',JSON.stringify(s))", kw)
    page.reload()


def text(page, sel):
    return page.locator(sel).inner_text()


# ---------- large beat display ----------
def show(page):
    go(page, "#backing")
    page.click("#bigopen")
    page.wait_for_selector("#big[open]")


def test_big_view_fills_the_window_with_taal_and_speed(page):
    show(page)
    box = page.locator("#big").bounding_box()
    assert (box["x"], box["y"], box["width"], box["height"]) == (0, 0, 1280, 900)
    assert text(page, "#bigtaal") == "Keherwa, 160 bpm"


@pytest.mark.parametrize("taal,beats", [("Rupak", 7), ("Teental", 16)])
def test_big_view_follows_every_beat(page, taal, beats):
    settings(page, taal=taal, beats={taal: 480})
    show(page)
    page.evaluate("""()=>{window.seen={};new MutationObserver(()=>{
      const t=id=>document.getElementById(id).textContent,lit=document.querySelector('#beats i.on');
      if(lit)seen[t('bignum')]=[t('bigmark'),t('bigbol'),lit.querySelector('small').textContent,lit.querySelector('span').textContent,big.classList.contains('sam')]
    }).observe(document.getElementById('big'),{subtree:true,childList:true,characterData:true,attributes:true})}""")
    page.click("#biggo")
    page.wait_for_function("n=>Object.keys(seen).filter(k=>+k).length===n", arg=beats)
    seen = page.evaluate("seen")
    for n in range(1, beats + 1):
        mark, bol, lit, lit_bol, sam = seen[str(n)]
        assert lit == str(n) and bol == lit_bol and sam == (n == 1)
        assert bool(mark) == (n in ((1, 4, 6) if taal == "Rupak" else (1, 5, 9, 13)))
    assert seen["1"][0] == ("0 Khali, sam" if taal == "Rupak" else "X Sam")


def test_big_view_starts_and_stops_and_keeps_the_chosen_drum(page):
    go(page, "#backing")
    page.click("[data-start=dholak]")
    show(page)
    assert text(page, "#biggo") == "Stop"
    page.click("#biggo")
    assert text(page, "#biggo") == "Start"
    assert text(page, "#bignum") == "–"
    page.click("#biggo")
    assert text(page, "#biggo") == "Stop"
    page.click("#bigclose")
    assert text(page, "[data-start=dholak]") == "Stop dholak"
    assert text(page, "[data-start=tabla]") == "Start tabla"


def test_escape_closes_the_big_view_and_the_beat_carries_on(page):
    go(page, "#backing")
    page.click("[data-start=tabla]")
    page.focus("#bigopen")
    page.keyboard.press("Enter")
    page.wait_for_selector("#big[open]")
    assert page.evaluate("big.contains(document.activeElement)")
    page.keyboard.press("Escape")
    page.wait_for_selector("#big:not([open])", state="attached")
    assert page.evaluate("document.activeElement.id") == "bigopen"
    assert text(page, "[data-start=tabla]") == "Stop tabla"


def test_sam_differs_by_more_than_colour_and_does_not_flash_with_reduced_motion(page):
    show(page)
    style = """on=>{big.classList.toggle('sam',on);const s=getComputedStyle(big),r=[s.backgroundColor,s.boxShadow];
      big.classList.remove('sam');return r}"""
    plain, sam = page.evaluate(style, False), page.evaluate(style, True)
    assert plain[0] != sam[0] and plain[1] != sam[1]
    page.emulate_media(reduced_motion="reduce")
    plain, sam = page.evaluate(style, False), page.evaluate(style, True)
    assert plain[0] == sam[0] and plain[1] != sam[1]


@pytest.mark.parametrize("w,h", [(320, 568), (568, 320), (390, 844)])
def test_big_view_fits_small_screens(page, w, h):
    settings(page, taal="Ektal")
    page.set_viewport_size({"width": w, "height": h})
    show(page)
    page.evaluate("bigmark.textContent='0 Khali, sam';bignum.textContent='12';bigbol.textContent='TiRaKiTa'")
    assert page.evaluate("""()=>big.scrollWidth<=big.clientWidth&&big.scrollHeight<=big.clientHeight&&
      [...big.querySelectorAll('p,button')].every(e=>{const r=document.createRange();r.selectNodeContents(e);const b=r.getBoundingClientRect();
        return b.left>=0&&b.right<=innerWidth})""")


# ---------- keeping the screen on ----------
def locked(page):
    page.add_init_script(FAKE_LOCK)
    page.reload()


def test_screen_lock_is_taken_again_after_coming_back(page):
    locked(page)
    page.click("[data-back=tabla]")
    page.wait_for_function("held===1")
    page.evaluate("hide(true)")
    page.wait_for_function("held===0")
    page.evaluate("hide(false)")
    page.wait_for_function("held===1")


def test_screen_lock_survives_a_change_of_taal(page):
    locked(page)
    go(page, "#backing")
    page.click("[data-start=tabla]")
    page.wait_for_function("held===1")
    page.select_option("#taal", "Dadra")
    page.wait_for_timeout(250)
    assert page.evaluate("held") == 1


def test_no_screen_lock_is_left_behind(page):
    locked(page)
    page.evaluate("document.querySelector('[data-back=tabla]').click();document.querySelector('[data-back=tanpura]').click()")
    page.wait_for_timeout(200)
    page.click("#quiet")
    page.wait_for_timeout(200)
    assert page.evaluate("held") == 0


def test_screen_stays_on_for_a_tune_played_once(page):
    locked(page)
    go(page, "#learn")
    page.click("#hear")
    page.wait_for_function("held===1")


# ---------- practice goal and history ----------
def at(page, when):
    page.clock.install(time=when)
    page.reload()
    go(page, "#learn")


def stored(page):
    return json.loads(page.evaluate("localStorage.getItem('harmonium-practice')") or "{}").get("days", {})


NOON = datetime.datetime(2026, 12, 25, 12, 0)


def test_backing_time_counts_and_idle_time_does_not(page):
    at(page, NOON)
    page.clock.run_for(60_000)
    assert stored(page) == {}
    page.click("#learning [data-back=tabla]")
    page.clock.run_for(125_000)
    page.click("#learning [data-back=tabla]")
    page.clock.run_for(60_000)
    assert 123 <= stored(page)["2026-12-25"] <= 127
    assert text(page, "#today") == "Today: 2 of 20 minutes"
    assert "practice" not in page.evaluate("localStorage.getItem('harmonium')||''")


def test_playing_keys_counts_but_stops_soon_after_the_last_note(page):
    at(page, NOON)
    for _ in range(10):
        page.keyboard.press("q")
        page.clock.run_for(3000)
    page.clock.run_for(60_000)
    assert 28 <= stored(page)["2026-12-25"] <= 36


def test_time_away_from_the_page_does_not_count(page):
    at(page, NOON)
    page.click("#learning [data-back=tabla]")
    page.clock.run_for(10_000)
    page.evaluate("Object.defineProperty(document,'hidden',{value:true,configurable:true})")
    page.clock.run_for(60_000)
    page.evaluate("Object.defineProperty(document,'hidden',{value:false,configurable:true})")
    page.clock.run_for(5_000)
    assert 13 <= stored(page)["2026-12-25"] <= 17


def test_midnight_starts_a_new_day(page):
    at(page, datetime.datetime(2026, 12, 25, 23, 58, 0))
    page.click("#learning [data-back=tabla]")
    page.clock.run_for(180_000)
    days = stored(page)
    assert 115 <= days["2026-12-25"] <= 121
    assert 58 <= days["2026-12-26"] <= 64
    assert text(page, "#today") == "Today: 1 of 20 minutes"


def fill(page, value):
    page.evaluate("v=>localStorage.setItem('harmonium-practice',v)", value if isinstance(value, str) else json.dumps(value))


def test_goal_is_kept_and_reached(page):
    fill(page, {"goal": 20, "days": {"2026-12-25": 900}})
    at(page, NOON)
    assert text(page, "#today") == "Today: 15 of 20 minutes"
    page.select_option("#goal", "15")
    assert text(page, "#today") == "Today: 15 of 15 minutes. Goal reached."
    page.reload()
    assert page.input_value("#goal") == "15"
    assert stored(page) == {"2026-12-25": 900}


def test_history_shows_four_weeks_with_words_for_each_day(page):
    fill(page, {"goal": 20, "days": {"2026-12-25": 60, "2026-12-24": 1500, "2026-11-28": 300, "2026-11-27": 999}})
    at(page, NOON)
    days = page.locator("#days li .say").all_text_contents()
    assert len(days) == 28
    assert days[0] == "Saturday 28 November: 5 minutes"
    assert days[-2:] == ["Thursday 24 December: 25 minutes, goal reached", "Friday 25 December: 1 minute"]


@pytest.mark.parametrize("bad", ["{", "null", "[]", '{"goal":"x","days":{"2026-12-25":"<b>","2026-12-24":-5}}', '{"goal":7,"days":null}'])
def test_damaged_history_is_ignored(page, bad):
    fill(page, bad)
    at(page, NOON)
    assert text(page, "#today") == "Today: 0 of 20 minutes"
    assert page.locator("#days li").count() == 28


def test_clearing_needs_a_second_tap_and_keeps_the_goal(page):
    fill(page, {"goal": 30, "days": {"2026-12-25": 900}})
    at(page, NOON)
    page.click("#wipe")
    assert text(page, "#wipe") == "Tap again to clear"
    assert stored(page) == {"2026-12-25": 900}
    page.clock.run_for(6000)
    assert text(page, "#wipe") == "Clear history"
    page.click("#wipe")
    page.click("#wipe")
    assert stored(page) == {}
    assert text(page, "#today") == "Today: 0 of 30 minutes"
    assert page.locator("#wipe").is_disabled()


def test_practice_says_where_it_is_kept_and_fits_a_narrow_phone(page):
    page.set_viewport_size({"width": 320, "height": 700})
    go(page, "#learn")
    assert "only in this browser" in text(page, "#practice")
    assert page.evaluate("document.documentElement.scrollWidth") <= 320
