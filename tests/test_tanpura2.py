"""A second tanpura, and a left/right balance for each."""
import json

import pytest

# Notes every tanpura pluck (its string buffer is 6.5 s at 22050 Hz), every damped source, panner and screen lock.
SPY = """(()=>{
  const start=AudioBufferSourceNode.prototype.start;window.plucks=[];window.locks=0;window.panners=[];
  AudioBufferSourceNode.prototype.start=function(t){
    if(this.buffer.sampleRate===22050&&this.buffer.length===143325)plucks.push({t,rate:this.playbackRate.value});
    return start.apply(this,arguments)};
  const pan=BaseAudioContext.prototype.createStereoPanner;
  BaseAudioContext.prototype.createStereoPanner=function(){const p=pan.call(this);panners.push(p);return p};
  if(self.WakeLock)WakeLock.prototype.request=async()=>{locks++;const e=new EventTarget();
    e.release=async()=>{locks--;e.dispatchEvent(new Event('release'))};return e};
})()"""
NO_PAN = "delete BaseAudioContext.prototype.createStereoPanner;delete window.StereoPannerNode"


def load(page, saved=None, script=SPY):
    page.add_init_script(script)
    if saved is not None:
        page.evaluate("s=>localStorage.setItem('harmonium',s)", json.dumps(saved))
    page.evaluate("location.hash='#backing'")
    page.reload()


def start(page, which):
    page.locator(f'[data-start="{which}"]').click()


def saved(page):
    return json.loads(page.evaluate("localStorage.harmonium"))


def slide(page, id, value):
    page.locator("#" + id).evaluate("(e,v)=>{e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))}", value)


def plucks(page, n):
    page.wait_for_function("n=>plucks.length>=n", arg=n, timeout=15000)
    return page.evaluate("plucks")


def test_each_has_its_own_switch(page):
    load(page)
    start(page, "tanpura2")
    assert page.locator('[data-start="tanpura2"]').inner_text() == "Stop second tanpura"
    assert page.locator('[data-start="tanpura"]').inner_text() == "Start tanpura"
    page.wait_for_selector("#stringsb li.on")
    assert page.locator("#strings li.on").count() == 0
    start(page, "tanpura")
    start(page, "tanpura2")
    assert page.locator('[data-start="tanpura"]').inner_text() == "Stop tanpura"
    assert page.locator('[data-start="tanpura2"]').inner_text() == "Start second tanpura"
    assert page.locator("#stringsb li.on").count() == 0


def test_its_settings_are_its_own_and_are_saved(page):
    load(page, {"tone1": "5", "tone2": "", "tpitch": "0", "tround": 40, "pvol": 80})
    page.select_option("#tone1b", "11")
    page.select_option("#tone2b", "9")
    page.select_option("#tpitchb", "12")
    slide(page, "troundb", 70)
    slide(page, "pvolb", 30)
    slide(page, "panb", 60)
    slide(page, "pan", -40)
    assert page.locator("#strings li").count() == 4
    assert page.locator("#stringsb li").count() == 5
    s = saved(page)
    assert (s["tone1"], s["tone2"], s["tpitch"], s["tround"], s["pvol"], s["pan"]) == ("5", "", "0", 40, 80, -40)
    assert (s["tone1b"], s["tone2b"], s["tpitchb"], s["troundb"], s["pvolb"], s["panb"]) == ("11", "9", "12", 70, 30, 60)
    page.reload()
    assert page.locator("#tone1b").input_value() == "11"
    assert page.locator("#panb").input_value() == "60"
    assert page.locator("#tone1").input_value() == "5"


def test_pitch_is_separate(page):
    load(page, {"tone1": "7", "tone1b": "7", "tpitchb": "12"})
    start(page, "tanpura")
    low = plucks(page, 1)[0]["rate"]
    start(page, "tanpura")
    n = len(page.evaluate("plucks"))
    start(page, "tanpura2")
    assert plucks(page, n + 1)[n]["rate"] == pytest.approx(low * 2)


def test_balance_moves_the_sound_and_starts_at_the_centre(page):
    load(page)
    start(page, "tanpura")
    # the two balance panners are made before any string's own
    assert page.evaluate("panners.slice(0,2).map(p=>p.pan.value)") == [0, 0]
    slide(page, "pan", -100)
    slide(page, "panb", 50)
    page.wait_for_function("Math.abs(panners[0].pan.value+1)<.02&&Math.abs(panners[1].pan.value-.5)<.02")
    assert page.locator("#pan").get_attribute("aria-valuetext") == "100 left"
    assert page.locator("#panb").get_attribute("aria-valuetext") == "50 right"


def test_they_do_not_pluck_together_even_with_the_same_round_time(page):
    load(page, {"tround": 25, "troundb": 25, "tpitchb": "12"})
    start(page, "tanpura")
    start(page, "tanpura2")
    page.select_option("#raga", "r:Yaman")        # a new raga restarts both
    page.evaluate("plucks.length=0")
    got = plucks(page, 10)
    first = [p["t"] for p in got if p["rate"] < 1.2]
    second = [p["t"] for p in got if p["rate"] > 1.2]
    # low Pa/Sa of the high one overlaps the low one's range, so compare every pair of plucks
    times = sorted(first + second)
    assert min(b - a for a, b in zip(times, times[1:])) > .15


def test_they_stay_apart_when_round_times_differ(page):
    load(page, {"tround": 25, "troundb": 30})
    start(page, "tanpura")
    start(page, "tanpura2")
    times = sorted(p["t"] for p in plucks(page, 20))
    assert min(b - a for a, b in zip(times, times[1:])) > .04


def test_stop_all_and_the_screen_lock_cover_the_second(page):
    load(page)
    start(page, "tanpura2")
    page.wait_for_function("locks===1")
    assert "live" in page.locator("#quiet").get_attribute("class")
    page.locator("#quiet").click()
    page.wait_for_function("locks===0")
    assert page.locator('[data-start="tanpura2"]').inner_text() == "Start second tanpura"
    assert "live" not in (page.locator("#quiet").get_attribute("class") or "")


def test_a_new_raga_or_sa_retunes_both(page):
    load(page)
    page.select_option("#raga", "r:Marwa")
    assert page.locator("#strings li").first.inner_text() == page.locator("#stringsb li").first.inner_text() == "N\u0323"
    start(page, "tanpura2")
    before = plucks(page, 1)[0]["rate"]
    page.select_option("#sa", "2")
    page.evaluate("plucks.length=0")
    assert plucks(page, 1)[0]["rate"] == pytest.approx(before * 2 ** (2 / 12))


def test_works_without_a_stereo_panner(page):
    load(page, script=SPY + ";" + NO_PAN)
    start(page, "tanpura")
    start(page, "tanpura2")
    plucks(page, 2)
    assert not page.locator("#pan").is_visible()
    assert not page.locator("#panb").is_visible()


def test_bad_saved_values_fall_back(page):
    load(page, {"pan": "x", "panb": None, "troundb": "x", "pvolb": {}, "tone1b": "99", "tpitchb": "x"})
    start(page, "tanpura2")
    plucks(page, 2)
    assert page.locator("#tone1b").input_value() == "auto"
    assert page.locator("#pan").input_value() == "0"


def test_each_string_swells_after_the_pluck_and_dies_away(page):
    """As measured on real tanpuras: the low Sa is louder a second after the pluck than at first."""
    page.click("#tabBacking")
    page.evaluate("()=>{const s=AudioBufferSourceNode.prototype.start;window.bufs=new Set();AudioBufferSourceNode.prototype.start=function(...a){bufs.add(this.buffer);return s.apply(this,a)}}")
    page.fill("#tround", "25")
    page.click("[data-start=tanpura]")
    page.wait_for_function("[...bufs].filter(b=>b.length===143325).length>=4", timeout=20000)
    got = page.evaluate("""()=>[...bufs].filter(b=>b.length===143325).map(b=>{const d=b.getChannelData(0),at=t=>{let s=0;for(let i=t*22050|0,e=i+4410;i<e;i++)s+=d[i]*d[i];return Math.sqrt(s/4410)};
      return{first:at(0),swell:Math.max(at(.5),at(.9),at(1.1)),late:at(5.8),peak:d.reduce((a,x)=>Math.max(a,Math.abs(x)),0)}})""")
    for g in got:
        assert g["late"] < g["swell"] / 3 and g["peak"] < .81
    assert sum(g["swell"] > g["first"] for g in got) >= 3


def test_tone_is_remembered(page):
    page.click("#tabBacking")
    page.fill("#ttone", "20")
    page.reload()
    assert page.input_value("#ttone") == "20"
