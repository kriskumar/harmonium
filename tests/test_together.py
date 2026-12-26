"""Where separately built features meet."""
import json

from test_tempo import bpm, climb, set_speed


def saved(page):
    return json.loads(page.evaluate("localStorage.harmonium"))


def save_setup(page, name):
    page.evaluate("location.hash='#play'")
    page.click("#presetNew")
    page.fill("#presetName", name)
    page.click("#presetForm button.go")


def test_recording_a_voice_stops_the_tuner(page):
    page.evaluate("location.hash='#settings'")
    page.click("#listen")
    page.wait_for_function("document.getElementById('listen').textContent==='Stop tuner'")
    # leaving Settings stops the tuner by itself, so start the recording without leaving
    page.evaluate("document.getElementById('vrec').click()")
    assert page.text_content("#listen") == "Start tuner"


def test_tuner_does_not_start_during_a_voice_recording(page):
    page.evaluate("location.hash='#play'")
    page.click("#vrec")
    page.wait_for_function("document.getElementById('vrec').textContent==='Stop recording'")
    page.evaluate("location.hash='#settings'")
    page.click("#listen")
    assert page.text_content("#listen") == "Start tuner"
    assert "recording" in page.text_content("#micsays")


def test_a_setup_saved_while_climbing_keeps_the_starting_speed(page):
    climb(page, 440, 10, 1, 480)
    page.wait_for_function("seen.length>0")
    save_setup(page, "One")
    assert saved(page)["presets"][0]["s"]["beats"] == {"Dadra": 440}


def test_a_setup_loaded_while_climbing_keeps_its_own_speed(page):
    dial = climb(page, 200, 10, 1, 480)
    save_setup(page, "Slow")
    page.evaluate("location.hash='#backing'")
    page.click('[data-start="manjira"]')
    set_speed(dial, 440)
    page.click('[data-start="manjira"]')
    page.wait_for_function("seen.some(x=>x[0]===450)")
    page.evaluate("location.hash='#play'")
    page.click("#presetLoad")
    page.evaluate("location.hash='#backing'")
    page.click('[data-start="manjira"]')
    assert bpm(dial) == 200


def test_a_setup_keeps_the_new_settings(page):
    page.evaluate("location.hash='#backing'")
    page.select_option("#climb", "5")
    page.select_option("#tone1b", "5")
    page.evaluate("location.hash='#settings'")
    page.locator('[data-cent="1"]').click()
    save_setup(page, "All")
    s = saved(page)["presets"][0]["s"]
    assert (s["climb"], s["tone1b"], s["cents"]) == (5, "5", 1)
    page.evaluate("location.hash='#settings'")
    page.locator('[data-cent="1"]').click()
    page.evaluate("location.hash='#backing'")
    page.select_option("#climb", "0")
    page.evaluate("location.hash='#play'")
    page.click("#presetLoad")
    now = saved(page)
    assert (now["climb"], now["tone1b"], now["cents"]) == (5, "5", 1)
    assert page.input_value("#cents") == "1" and page.input_value("#climb") == "5"


def test_a_fill_while_climbing_keeps_the_starting_speed(page):
    dial = climb(page, 440, 10, 1, 480)
    page.click('[data-start="tabla"]')
    page.wait_for_function("seen.length>0")
    page.click("#fill")
    page.wait_for_function("document.getElementById('partnote').textContent===''")
    page.wait_for_function("seen.length>1")
    page.click("#ending")
    page.wait_for_function("document.getElementById('ending').disabled")
    assert bpm(dial) == 440


def test_a_setup_keeps_the_pattern_of_its_taal(page):
    page.evaluate("location.hash='#backing'")
    page.select_option("#style", "laggi")
    save_setup(page, "Lively")
    assert saved(page)["presets"][0]["s"]["style"] == {"Keherwa": "laggi"}
    page.evaluate("location.hash='#backing'")
    page.select_option("#style", "theka")
    page.select_option("#taal", "Dadra")
    page.select_option("#style", "slow")
    page.evaluate("location.hash='#play'")
    page.click("#presetLoad")
    assert saved(page)["style"] == {"Keherwa": "laggi", "Dadra": "slow"}
    assert page.input_value("#style") == "laggi"
    assert "Laggi" in page.locator("#style option:checked").text_content()
    assert page.locator("#beats span").first.text_content() == "Dha Te"


def test_the_large_beat_follows_a_new_pattern(page):
    dial = page.locator('.speed[data-speed="taal"]')
    page.evaluate("location.hash='#backing'")
    set_speed(dial, 400)
    page.select_option("#style", "laggi")
    page.click('[data-start="tabla"]')
    page.click("#bigopen")
    page.wait_for_function("document.getElementById('bignum').textContent==='1'&&document.getElementById('bigbol').textContent==='Dha Te'")
