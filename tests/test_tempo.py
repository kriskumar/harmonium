"""Tempo tools on the Backing tab: tap tempo."""
import json


def taal(page):
    page.evaluate("location.hash='#backing'")
    return page.locator('.speed[data-speed="taal"]')


def bpm(dial):
    return int(dial.locator("input").input_value())


def tap(dial, gaps):
    """Tap with exact gaps (ms) by giving each press its own time stamp."""
    dial.locator("[data-tap]").evaluate("""(b,gaps)=>{let t=performance.now();
      const go=()=>{const e=new PointerEvent('pointerdown',{bubbles:true,button:0});
        Object.defineProperty(e,'timeStamp',{value:t});b.dispatchEvent(e)};
      go();for(const g of gaps){t+=g;go()}}""", gaps)


def test_tapping_sets_the_taal_speed_and_saves_it(page):
    dial = taal(page)
    tap(dial, [500, 500, 500])
    assert bpm(dial) == 120
    assert json.loads(page.evaluate("localStorage.harmonium"))["beats"]["Keherwa"] == 120


def test_one_tap_changes_nothing(page):
    dial = taal(page)
    before = bpm(dial)
    tap(dial, [])
    assert bpm(dial) == before


def test_a_long_pause_starts_a_new_count(page):
    dial = taal(page)
    tap(dial, [500, 500, 5000, 400])
    assert bpm(dial) == 150


def test_only_the_latest_taps_count(page):
    dial = taal(page)
    tap(dial, [1000, 1000] + [500] * 8)
    assert bpm(dial) == 120


def test_keyboard_can_tap(page):
    dial = taal(page)
    b = dial.locator("[data-tap]")
    b.focus()
    for _ in range(3):
        page.keyboard.press("Enter")
        page.wait_for_timeout(400)
    assert 125 <= bpm(dial) <= 155


def test_tunes_and_ragas_can_be_tapped_too(page):
    page.evaluate("location.hash='#learn'")
    dial = page.locator('.speed[data-speed="tune"]')
    tap(dial, [600, 600])
    assert bpm(dial) == 100
    assert page.locator('#about .speed[data-speed="raga"] [data-tap]').count() == 1


def set_speed(dial, v):
    dial.locator("input").evaluate("(el,v)=>{el.value=v;el.dispatchEvent(new Event('input',{bubbles:true}))}", v)


def test_half_and_double(page):
    dial = taal(page)
    set_speed(dial, 100)
    dial.locator('[data-times="2"]').click()
    assert bpm(dial) == 200
    dial.locator('[data-times="0.5"]').click()
    dial.locator('[data-times="0.5"]').click()
    assert bpm(dial) == 50


def test_half_and_double_are_off_when_out_of_range(page):
    dial = taal(page)
    set_speed(dial, 241)
    assert dial.locator('[data-times="2"]').is_disabled()
    set_speed(dial, 59)
    assert dial.locator('[data-times="0.5"]').is_disabled()
    set_speed(dial, 60)
    assert dial.locator('[data-times="0.5"]').is_enabled()


def climb(page, start, by, every, to):
    dial = taal(page)
    page.select_option("#taal", "Dadra")
    set_speed(dial, start)
    page.select_option("#climb", str(by))
    page.select_option("#climbEvery", str(every))
    page.fill("#climbTo", str(to))
    page.locator("#climbTo").dispatch_event("change")
    page.evaluate("""()=>{window.seen=[];const o=document.querySelector('.speed[data-speed=taal] input');let was=o.value;
      const look=()=>{if(o.value!==was){was=o.value;seen.push([+was,document.querySelector('#beats .on small')?.textContent])}requestAnimationFrame(look)};look()}""")
    page.click('[data-start="manjira"]')
    return dial


def test_speed_climbs_on_sam_and_stops_at_the_limit(page):
    dial = climb(page, 440, 10, 1, 465)
    page.wait_for_timeout(4200)
    seen = page.evaluate("seen")
    assert [v for v, _ in seen] == [450, 460, 465]
    assert all(beat in ("6", "1") for _, beat in seen), seen


def test_stopping_goes_back_to_the_starting_speed(page):
    dial = climb(page, 440, 10, 1, 480)
    page.wait_for_function("seen.length>0")
    page.click('[data-start="manjira"]')
    assert bpm(dial) == 440
    assert json.loads(page.evaluate("localStorage.harmonium"))["beats"]["Dadra"] == 440


def test_it_waits_the_chosen_number_of_cycles(page):
    climb(page, 480 - 20, 10, 2, 480)
    page.wait_for_timeout(1300)
    assert page.evaluate("seen") == []
    page.wait_for_function("seen.length===1")


def test_it_is_off_by_default(page):
    taal(page)
    assert page.input_value("#climb") == "0"


def test_a_speed_set_by_hand_while_climbing_is_the_one_kept(page):
    dial = climb(page, 440, 10, 1, 480)
    page.wait_for_function("seen.length>0")
    set_speed(dial, 300)
    page.click('[data-start="manjira"]')
    assert bpm(dial) == 300
