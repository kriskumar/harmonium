"""More taals, their patterns, and the fill and ending on the Backing tab."""
import json
import re

import pytest
from conftest import ROOT

HTML = (ROOT / "index.html").read_text()
STROKES = re.findall(r"\b(\w+):'SUQz", HTML)
# Name every recorded stroke as it is decoded, then write down when each is played.
LISTEN = """(()=>{const names=%s;let k=0;window.hits=[];
const P=BaseAudioContext.prototype,dec=P.decodeAudioData;
P.decodeAudioData=function(raw,ok,no){const n=names[k++];return dec.call(this,raw,b=>{b.stroke=n;ok(b)},no)};
const A=AudioBufferSourceNode.prototype,go=A.start;
A.start=function(t,...x){if(this.buffer?.stroke)hits.push([this.buffer.stroke,t]);return go.call(this,t,...x)}})()""" % json.dumps(STROKES)

NEW = {
    "Chautaal": ("X2 02 22 02 32 42", "Dha Dha Din Ta KiTe Dha Din Ta TeTe KaTa GaDi GaNa"),
    "Dhamar": ("X5 22 03 34", "Ka Dhe Te Dhe Te Dha – Ga Te Te Te Te Ta –"),
    "Tilwada": ("X4 24 04 34", "Dha TiRaKiTa Dhin Dhin Dha Dha Tin Tin Ta TiRaKiTa Dhin Dhin Dha Dha Dhin Dhin"),
    "Jhoomra": ("X3 24 03 34", "Dhin –Dha TiRaKiTa Dhin Dhin DhaGe TiRaKiTa Tin –Ta TiRaKiTa Dhin Dhin DhaGe TiRaKiTa"),
    "Sooltaal": ("X2 02 22 32 02", "Dha Dha Din Ta KiTe Dha TeTe KaTa GaDi GaNa"),
    "Tevra": ("X3 22 32", "Dha Din Ta TeTe KaTa GaDi GaNa"),
}
BEATS = {"Keherwa": 8, "Bhajani": 8, "Dadra": 6, "Rupak": 7, "Jhaptal": 10, "Ektal": 12, "Deepchandi": 14, "Addha": 16,
         "Teental": 16, "Chautaal": 12, "Dhamar": 14, "Tilwada": 16, "Jhoomra": 14, "Sooltaal": 10, "Tevra": 7}


@pytest.fixture(autouse=True)
def backing(page):
    page.evaluate("location.hash='#backing'")


def load(page, **s):
    page.add_init_script(LISTEN)
    page.evaluate("s=>localStorage.setItem('harmonium',JSON.stringify(s))", s)
    page.goto(page.url.split("#")[0] + "#backing")
    page.reload()
    page.wait_for_timeout(300)


def cells(page):
    return page.locator("#beats i span").evaluate_all("a=>a.map(x=>x.textContent.replaceAll(' ',''))")


def saved(page):
    return json.loads(page.evaluate("localStorage.harmonium"))


def onsets(page, bpm):
    """What sounded, as (beat from the first stroke, set of strokes)."""
    out = {}
    hits = page.evaluate("hits")
    t0 = hits[0][1]
    for name, t in hits:
        out.setdefault(round((t - t0) * bpm / 60 * 4) / 4, set()).add(name)
    return out


def start(page, drum="tabla"):
    page.locator(f'[data-start="{drum}"]').click()


def test_new_taals_have_their_sections_and_theka(page):
    for name, (parts, theka) in NEW.items():
        page.select_option("#taal", name)
        got = page.locator("#beats li").evaluate_all(
            "a=>a.map(l=>l.querySelector('b').textContent[0]+l.querySelectorAll('i').length).join(' ')")
        assert (name, got) == (name, parts)
        assert cells(page) == theka.split()


def test_pakhawaj_bols_reach_recorded_strokes(page):
    load(page, taal="Chautaal", beats={"Chautaal": 480})
    start(page)
    page.wait_for_timeout(1700)
    got = onsets(page, 480)
    assert got[0] == {"na", "ge2"} and got[2] == {"tun"}
    assert got[4] == {"ke"} and got[4.5] == {"te"}
    assert got[8] == {"te"} and got[9] == {"ke"} and got[9.5] == {"na"}
    assert got[10] == {"ge"} and got[10.5] == {"tun"}


def test_dholak_plays_every_beat_of_dhamar(page):
    load(page, taal="Dhamar", beats={"Dhamar": 480})
    start(page, "dholak")
    page.wait_for_timeout(1900)
    got = onsets(page, 480)
    assert [b for b in range(14) if b in got] == [0, 1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 12]


def test_every_pattern_fills_its_cycle(page):
    for name, n in BEATS.items():
        page.select_option("#taal", name)
        assert len(cells(page)) == n
        for v in page.locator("#style:enabled option").evaluate_all("a=>a.map(o=>o.value)"):
            page.select_option("#style", v)
            assert (name, v, len(cells(page))) == (name, v, n)


def test_first_four_taals_offer_patterns_and_a_laggi(page):
    for name in ["Keherwa", "Dadra", "Bhajani"]:
        page.select_option("#taal", name)
        labels = page.locator("#style option").all_text_contents()
        assert {"Theka", "Automatic", "Laggi", "Slow"} <= set(labels), name
    page.select_option("#taal", "Teental")
    assert {"Theka", "Automatic", "Slow", "Fast", "Punjabi"} <= set(page.locator("#style option").all_text_contents())
    page.select_option("#taal", "Ektal")
    assert page.locator("#style").is_disabled()


def test_pattern_has_a_note_but_no_credit(page):
    page.select_option("#taal", "Keherwa")
    page.select_option("#style", "laggi")
    assert page.locator("#stylenote").text_content() == ""
    page.select_option("#style", "dhumali")
    assert page.locator("#stylenote").text_content() == "Teachers differ on beat 6."
    page.select_option("#style", "slow")
    assert "made for this page" in page.locator("#stylenote").text_content()


def test_pattern_is_kept_for_each_taal(page):
    load(page, taal="Keherwa", beats={"Keherwa": 200})
    page.select_option("#style", "laggi")
    page.select_option("#taal", "Teental")
    assert page.input_value("#style") == "theka"
    page.reload()
    page.select_option("#taal", "Keherwa")
    assert page.input_value("#style") == "laggi"
    assert saved(page)["beats"] == {"Keherwa": 200}


@pytest.mark.parametrize("bad", ["x", 5, None, {"Keherwa": "nope"}, {"Keherwa": "constructor"}, []])
def test_bad_saved_pattern_falls_back(page, bad):
    load(page, taal="Keherwa", style=bad)
    assert page.input_value("#style") == "theka"
    assert cells(page)[0] == "Dha"


def test_automatic_follows_the_speed(page):
    seen = []
    for bpm in (60, 180, 400):
        load(page, taal="Teental", beats={"Teental": bpm}, style={"Teental": "auto"})
        seen.append(cells(page))
    shown = []
    for v in ("slow", "theka", "fast"):
        page.select_option("#style", v)
        shown.append(cells(page))
    assert seen == shown


def test_automatic_shows_the_new_pattern_when_the_speed_moves(page):
    load(page, taal="Teental", beats={"Teental": 180}, style={"Teental": "auto"})
    page.locator('.speed[data-speed="taal"] input').evaluate("e=>{e.value=60;e.dispatchEvent(new Event('input',{bubbles:true}))}")
    assert cells(page)[0] != "Dha"


def test_new_pattern_waits_for_sam(page):
    load(page, taal="Keherwa", beats={"Keherwa": 240})
    start(page)
    page.wait_for_timeout(500)
    page.select_option("#style", "laggi")
    assert cells(page)[0] == "Dha"
    page.wait_for_timeout(3300)
    got = onsets(page, 240)
    assert [b for b in got if b < 8 and b % 1] == []
    assert [b for b in got if 8 <= b < 12 and b % 1] == [8.5, 9.5, 10.5, 11.5]
    assert cells(page)[0] == "DhaTe"


def test_fill_leads_into_sam_once(page):
    load(page, taal="Keherwa", beats={"Keherwa": 180})
    start(page)
    page.locator("#fill").click()
    page.wait_for_timeout(5700)
    got = onsets(page, 180)
    assert min(b for b in got if b % 1) in (4.25, 4.5)
    assert max(b for b in got if b % 1) in (7.5, 7.75)
    assert got[8] == {"na", "ge2"} and 15 in got


def test_late_fill_waits_for_the_next_cycle(page):
    load(page, taal="Keherwa", beats={"Keherwa": 240})
    start(page)
    page.wait_for_timeout(1550)   # past beat 6
    page.locator("#fill").click()
    page.wait_for_timeout(2700)
    got = onsets(page, 240)
    assert 12 < min(b for b in got if b % 1) < 13


@pytest.mark.parametrize("name", BEATS)
def test_ending_is_three_equal_phrases_landing_on_sam(page, name):
    load(page, taal=name, beats={name: 480})
    start(page)
    page.locator("#ending").click()
    page.locator('[data-start="tabla"]', has_text="Start").wait_for(timeout=9000)
    got = onsets(page, 480)
    last = max(got)
    assert last % BEATS[name] == 0 and last > 0
    assert got[last] == {"na", "ge2"}
    # A phrase starts with Te, and only its last stroke is Dha.
    dha = [b for b in sorted(got) if got[b] == {"na", "ge2"}][-3:]
    gap = dha[1] - dha[0]
    assert dha[2] - dha[1] == gap
    def phrase(end, size):
        return [(b - end, got[b]) for b in sorted(got) if end - size <= b <= end]
    size = 2 if BEATS[name] > 6 else 1
    a, b, c = (phrase(d, size) for d in dha)
    assert a == b == c and len(a) == size * 2 + 1 and a[0][1] == {"te"}
    # and nothing sounds between the phrases
    assert len([x for x in got if x >= dha[0] - size]) == 3 * len(a)


def test_buttons_need_a_drum(page):
    load(page)
    assert page.locator("#fill").is_disabled() and page.locator("#ending").is_disabled()
    start(page, "manjira")
    assert page.locator("#fill").is_disabled() and page.locator("#ending").is_enabled()
    start(page)
    assert page.locator("#fill").is_enabled()


def test_with_a_tune_sam_stays_in_step_and_the_tune_outlasts_the_ending(page):
    load(page, taal="Keherwa", loop=True, lesson=0, speeds={"0": 240}, style={"Keherwa": "laggi"})
    page.evaluate("location.hash='#learn'")
    page.evaluate("document.querySelector('[data-start=tabla]').click()")
    page.wait_for_timeout(300)
    page.evaluate("hits.length=0")
    page.locator("#hear").click()
    page.evaluate("document.querySelector('#ending').click()")
    page.wait_for_function("document.querySelector('[data-start=tabla]').textContent.startsWith('Start')", timeout=9000)
    got = onsets(page, 240)
    assert max(got) % 8 == 0
    assert page.locator("#hear").text_content() == "Stop"


def test_help_explains_patterns(page):
    text = page.locator("#backing-help").text_content()
    for word in ("Laggi", "Tihai", "Chautaal"):
        assert word in text


def test_help_explains_the_ragas_without_pointing_to_other_websites(page):
    links = page.eval_on_selector_all("#guide a[href^=http]", "a=>a.map(x=>x.href)")
    assert links == ["https://music.pranaapp.org/"]
    text = page.locator("#guide").text_content()
    for word in ("Wikipedia", "Ragajunglism", "iTablaPro", "sites listed"):
        assert word not in text
    for word in ("gharanas", "Bibhas is the Bhairav form", "36 to 96 overtones", "Bhupali"):
        assert word in text
