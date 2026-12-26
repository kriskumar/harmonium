"""Saved setups: name, load, update, rename and delete everything the controls hold."""
import json

import pytest


def saved(page):
    return page.evaluate("JSON.parse(localStorage.getItem('harmonium'))")


def patch(page, **kw):
    """Change what is stored, then open the page again."""
    page.evaluate("kw=>localStorage.setItem('harmonium',JSON.stringify({...JSON.parse(localStorage.getItem('harmonium')||'{}'),...kw}))", kw)
    page.reload()


def slide(page, sel, v):
    page.eval_on_selector(sel, "(e,v)=>{e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))}", v)


def go(page, tab):
    page.click(f"nav a[href='#{tab}']")


def keep(page, name):
    go(page, "play")
    page.click("#presetNew")
    page.fill("#presetName", name)
    page.click("#presetForm .go")


def load(page, name):
    go(page, "play")
    page.select_option("#preset", label=name)
    page.click("#presetLoad")


def bhajan(page):
    """A setup that differs from the defaults in every kind of control."""
    page.select_option("#raga", "r:Bhupali")
    page.select_option("#sa", "4")
    page.click("#trem")
    go(page, "backing")
    page.select_option("#taal", "Dadra")
    slide(page, "[data-speed=taal] input", 133)
    slide(page, "#tvol", 20)
    page.select_option("#tone1", "9")
    page.select_option("#tpitch", "12")
    go(page, "settings")
    page.select_option("#sound", "nasal")
    page.select_option("#reeds", "4")
    slide(page, "#vol", 40)
    page.select_option("#tuning", "pure")


KEYS = ["raga", "sa", "trem", "taal", "tvol", "tone1", "sound", "reeds", "bright", "vol", "tuning", "lesson", "male2", "chord"]


def test_load_brings_back_settings_controls_and_marks(page):
    keep(page, "Plain")
    bhajan(page)
    want = {k: saved(page)[k] for k in KEYS}
    keep(page, "Om Jai")
    load(page, "Plain")
    s = saved(page)
    assert (s["raga"], s["sa"], s["taal"], s["tvol"], s["sound"], s["trem"]) == ("", 0, "Keherwa", 70, "classic", False)
    assert page.locator("#keys .in").count() == 0
    load(page, "Om Jai")
    s = saved(page)
    assert {k: s[k] for k in KEYS} == want
    for k in ["raga", "sa", "taal", "tvol", "tone1", "tpitch", "sound", "reeds", "bright", "vol", "tuning"]:
        assert page.input_value("#" + k) == str(s[k]), k
    assert page.locator("#keys .in").count() > 0
    assert page.get_attribute("#trem", "aria-pressed") == "true"
    assert page.locator("#male2").is_visible()
    assert page.locator("#beats i").count() == 6
    assert "133" in page.text_content("[data-speed=taal] output")
    assert "Sa sounds as E" in page.text_content("#pitch")


def test_load_keeps_songs_recording_and_other_speeds(page):
    patch(page, songs=[{"id": 1000, "name": "Mine", "text": "S R G"}], take=[[0, 60, 1]], speeds={"1000": 77})
    keep(page, "A")
    patch(page, songs=[{"id": 1000, "name": "Mine", "text": "S R G"}, {"id": 1001, "name": "Later", "text": "S"}],
          take=[[0, 62, 1]], speeds={"1000": 99}, beats={"Teental": 200})
    load(page, "A")
    s = saved(page)
    assert [o["name"] for o in s["songs"]] == ["Mine", "Later"]
    assert s["take"] == [[0, 62, 1]]
    assert s["speeds"]["1000"] == 99 and s["beats"]["Teental"] == 200
    assert not {"songs", "take", "presets", "dSa", "dPa"} & set(s["presets"][0]["s"])


def test_a_speed_left_at_normal_comes_back(page):
    go(page, "backing")
    was = page.text_content("[data-speed=taal] output")
    keep(page, "A")
    slide(page, "[data-speed=taal] input", 222)
    load(page, "A")
    assert page.text_content("[data-speed=taal] output") == was


def test_own_song_and_its_place_come_back(page):
    patch(page, songs=[{"id": 1000, "name": "Mine", "text": "S R G"}], raga="r:Bhupali", lesson=1000)
    keep(page, "A")
    go(page, "learn")
    page.select_option("#lesson", "-2")
    load(page, "A")
    assert saved(page)["lesson"] == 1000 and page.input_value("#lesson") == "1000"


def test_update_rename_delete(page):
    keep(page, "A")
    page.select_option("#sa", "5")
    page.click("#presetUpdate")
    page.select_option("#sa", "2")
    page.click("#presetLoad")
    assert page.input_value("#sa") == "5"
    page.click("#presetRename")
    assert page.input_value("#presetName") == "A"
    page.fill("#presetName", "<b>B</b>")
    page.keyboard.press("Enter")
    assert page.locator("#preset option").all_text_contents() == ["<b>B</b>"]
    page.click("#presetDelete")
    assert len(saved(page)["presets"]) == 1
    page.click("#presetDelete")
    assert saved(page)["presets"] == []
    assert page.is_disabled("#presetLoad")


def test_name_is_needed_and_not_repeated(page):
    keep(page, "  ")
    assert page.text_content("#presetSays")
    page.click("#presetCancel")
    keep(page, "A")
    keep(page, "A")
    assert page.text_content("#presetSays")
    assert len(saved(page)["presets"]) == 1


def test_setups_survive_a_reload(page):
    page.select_option("#sa", "7")
    keep(page, "A")
    page.select_option("#sa", "0")
    page.reload()
    load(page, "A")
    assert page.input_value("#sa") == "7"


def test_bad_and_unknown_values_are_ignored(page):
    patch(page, tvol=33, presets=[None, {"id": "x"}, {"id": 1, "name": "Odd", "s": {
        "raga": "r:Nope", "sa": 99, "taal": "Nope", "tvol": 900, "sound": None, "reeds": [], "trem": "yes",
        "speeds": None, "beats": 4, "lesson": 4242, "nonsense": 1, "songs": [1], "mvol": 11}}])
    load(page, "Odd")
    s = saved(page)
    assert (s["raga"], s["sa"], s["taal"], s["tvol"], s["sound"], s["reeds"], s["trem"], s["lesson"]) == \
        ("", 0, "Keherwa", 33, "classic", 3, False, 0)
    assert s["mvol"] == 11 and s["songs"] == [] and "nonsense" not in s


@pytest.mark.parametrize("bad", ["x", None, {"a": 1}])
def test_a_damaged_list_does_not_stop_the_app(page, bad):
    patch(page, presets=bad, playlists=bad)
    keep(page, "A")
    assert len(saved(page)["presets"]) == 1


SPY = """()=>{window.rates=[];window.aims=[];
 const s=AudioBufferSourceNode.prototype.start;
 AudioBufferSourceNode.prototype.start=function(...a){if(Math.abs(this.buffer.duration-6.5)<.01)rates.push(this.playbackRate.value);return s.apply(this,a)};
 const t=AudioParam.prototype.setTargetAtTime;
 AudioParam.prototype.setTargetAtTime=function(...a){aims.push(a[0]);return t.apply(this,a)}}"""


def test_playing_tabla_and_tanpura_carry_on_with_the_new_setup(page):
    page.evaluate(SPY)
    bhajan(page)
    keep(page, "Om Jai")
    patch(page, raga="", sa=0, trans=0, tuning="equal", taal="Teental", tone1="auto", tpitch=0, tvol=70)
    page.evaluate(SPY)
    page.click("#playing [data-back=tabla]")
    page.click("#playing [data-back=tanpura]")
    page.wait_for_function("rates.length>0")
    page.evaluate("()=>{rates.length=0;aims.length=0}")
    load(page, "Om Jai")
    assert page.text_content("#playing [data-back=tabla]") == "Tabla: on"
    assert page.text_content("#playing [data-back=tanpura]") == "Tanpura: on"
    page.wait_for_function("rates.length>0")
    # First string Dha, 9 above a Sa of E an octave up, less an octave: key 61, tuned 5/3 above Sa.
    want = 440 * 2 ** ((64 - 69) / 12) * (5 / 3) / 2 / 130.81
    assert page.evaluate("rates[0]") == pytest.approx(want, rel=.002)
    assert page.evaluate("aims.some(x=>Math.abs(x-.064)<1e-6)")          # tabla volume 20
    go(page, "backing")
    page.wait_for_function("document.querySelectorAll('#beats i.on').length===1")
    assert page.locator("#beats i").count() == 6


def test_same_taal_changes_speed_without_starting_again(page):
    patch(page, taal="Teental", beats={"Teental": 240})
    keep(page, "Fast")
    patch(page, beats={"Teental": 60})
    page.click("#playing [data-back=tabla]")
    page.evaluate("()=>{window.lit=[];new MutationObserver(()=>{const k=[...document.querySelectorAll('#beats i')].findIndex(e=>e.classList.contains('on'));if(k>=0&&lit.at(-1)?.[0]!==k)lit.push([k,performance.now()])}).observe(document.querySelector('#beats'),{subtree:true,attributes:true})}")
    page.wait_for_function("lit.length>=2")
    page.click("#presetLoad")
    page.wait_for_function("lit.length>=7")
    lit = page.evaluate("lit")
    assert [k for k, _ in lit] == list(range(lit[0][0], lit[0][0] + len(lit)))
    assert lit[6][1] - lit[5][1] < 500


def test_loading_starts_nothing(page):
    page.click("#dSa")
    keep(page, "A")
    page.click("#quiet")
    page.click("#presetLoad")
    assert not page.locator("#quiet.live").count()


def test_loading_during_a_tune_stops_it(page):
    keep(page, "A")
    go(page, "learn")
    page.click("#hear")
    page.evaluate("document.querySelector('#presetLoad').click()")
    assert page.text_content("#hear") == "Hear it"


def test_settings_added_later_are_included(page, base):
    """Another feature only needs a default in S and a control with the same id."""
    def altered(route):
        t = route.fetch().text()
        t = t.replace("const S={reeds:3,", "const S={extra:5,extraMode:'a',reeds:3,", 1)
        t = t.replace('<div id="playing">', '<input id="extra" type="number" min="1" max="9" value="5">'
                      '<select id="extraMode"><option>a</option><option>b</option></select><output id="heard"></output><div id="playing">', 1)
        t = t.replace("// ---------- help ----------", "for(const id of ['extra','extraMode'])$(id).onchange=e=>{S[id]=id==='extra'?+e.target.value:e.target.value;$('heard').textContent=S.extra+S.extraMode;save()};\n// ---------- help ----------", 1)
        route.fulfill(body=t, content_type="text/html")
    page.route(base, altered)
    page.reload()
    page.fill("#extra", "8")
    page.keyboard.press("Tab")
    page.select_option("#extraMode", "b")
    keep(page, "A")
    page.fill("#extra", "2")
    page.keyboard.press("Tab")
    page.select_option("#extraMode", "a")
    load(page, "A")
    assert (page.input_value("#extra"), page.input_value("#extraMode"), page.text_content("#heard")) == ("8", "b", "8b")
