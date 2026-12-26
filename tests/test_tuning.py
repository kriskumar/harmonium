"""Fine tuning by cents or by frequency, and the microphone tuner."""
import json
import math

import pytest

# Remember every sound source the app makes, so its pitch can be read.
SPY = """()=>{window.oscs=[];window.srcs=[];const P=BaseAudioContext.prototype;
  for(const [make,list] of [['createOscillator',oscs],['createBufferSource',srcs]]){
    const was=P[make];P[make]=function(){const n=was.call(this);list.push(n);return n}}}"""


def saved(page):
    return json.loads(page.evaluate("localStorage.harmonium"))


def settings(page):
    page.evaluate("location.hash='#settings'")
    page.locator("#cents").wait_for()


def fine(page, cents):
    page.locator("#cents").evaluate(
        "(e,v)=>{e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))}", cents)


def cents_between(a, b):
    return 1200 * math.log2(a / b)


# ---------- fine tuning ----------
def test_the_slider_moves_sa_and_shows_its_frequency(page):
    settings(page)
    fine(page, 20)
    assert cents_between(page.evaluate("hertz(60)"), 261.6256) == pytest.approx(20, abs=.01)
    assert "264.67 Hz" in page.locator("#pitch").inner_text()
    assert page.locator("#centsays").inner_text() == "+20 cents"
    assert page.locator("#sahz").input_value() == "264.7"
    assert saved(page)["cents"] == 20


def test_the_buttons_move_one_cent_and_stop_at_the_end(page):
    settings(page)
    page.get_by_role("button", name="Lower by 1 cent").click()
    assert saved(page)["cents"] == -1
    fine(page, 50)
    page.get_by_role("button", name="Higher by 1 cent").click()
    assert saved(page)["cents"] == 50


def test_fine_tuning_is_kept_and_bad_values_fall_back(page):
    settings(page)
    for kept, shown in ((-12, "-12"), ("junk", "0"), (999, "0"), (None, "0")):
        page.evaluate("v=>localStorage.harmonium=JSON.stringify({cents:v})", kept)
        page.reload()
        assert page.locator("#cents").input_value() == shown


@pytest.mark.parametrize("typed,sa,cents", [("265", 0, 22), ("130.81", 0, 0), ("285", 1, 48), ("440", 9, 0)])
def test_typing_a_frequency_sets_key_and_cents(page, typed, sa, cents):
    settings(page)
    page.locator("#sahz").fill(typed)
    page.locator("#sahz").press("Enter")
    assert (saved(page)["sa"], saved(page)["cents"]) == (sa, cents)
    assert page.locator("#sa").input_value() == str(sa)


def test_typing_a_frequency_allows_for_transpose(page):
    settings(page)
    page.locator("#trans").select_option("2")
    page.locator("#sahz").fill("440")
    page.locator("#sahz").press("Enter")
    assert saved(page)["sa"] == 7
    assert "440.00 Hz" in page.locator("#pitch").inner_text() or "220.00 Hz" in page.locator("#pitch").inner_text()


@pytest.mark.parametrize("typed", ["", "5", "99999"])
def test_an_impossible_frequency_changes_nothing(page, typed):
    settings(page)
    page.locator("#sahz").fill(typed)
    page.locator("#sahz").press("Enter")
    assert page.locator("#sahz").input_value() == "261.6"
    assert page.locator("#cents").input_value() == "0"


def test_a_sounding_reed_glides_without_starting_again(page):
    page.evaluate(SPY)
    page.locator('#dSa').click()
    page.wait_for_function("oscs.length>1")
    settings(page)
    n, before = page.evaluate("[oscs.length,oscs.at(-1).frequency.value]")
    fine(page, 30)
    page.wait_for_timeout(50)
    after = page.evaluate("[oscs.length,oscs.at(-1).frequency.value]")
    assert after[0] == n
    assert cents_between(after[1], before) == pytest.approx(30, abs=.1)


@pytest.mark.parametrize("start", ["tanpura", "strumup"])
def test_ringing_strings_follow(page, start):
    page.evaluate(SPY)
    page.evaluate("location.hash='#backing'")
    page.locator('[data-start="tanpura"]' if start == "tanpura" else "#strumup").click()
    page.wait_for_function("srcs.some(s=>s.buffer?.duration>3&&!s.loop)")
    settings(page)
    at = "srcs.find(s=>s.buffer?.duration>3&&!s.loop).playbackRate.value"
    before = page.evaluate(at)
    fine(page, -40)
    page.wait_for_timeout(50)
    assert cents_between(page.evaluate(at), before) == pytest.approx(-40, abs=.1)


@pytest.mark.parametrize("drum", ["tabla", "dholak"])
def test_drums_follow_without_jumping_an_octave(page, drum):
    """G is the highest Sa before the drums drop an octave; sharpening it must not drop them."""
    page.evaluate(SPY)
    page.locator("#sa").select_option("7")
    page.evaluate("location.hash='#backing'")
    page.locator(f'[data-start="{drum}"]').click()
    settings(page)

    # The highest rate belongs to a right-hand stroke, which follows Sa fully.
    def top():
        page.wait_for_function("srcs.filter(s=>s.buffer&&!s.loop).length>9", timeout=9000)
        return page.evaluate("Math.max(...srcs.filter(s=>!s.loop).map(s=>s.playbackRate.value))")
    before = top()
    fine(page, 50)
    page.wait_for_timeout(300)
    page.evaluate("srcs.length=0")
    assert cents_between(top(), before) == pytest.approx(50, abs=12)   # each stroke varies by 5 cents


# ---------- finding the pitch ----------
# A tone of the given overtones, 4096 samples long.
TONE = """([f,parts,rate,noise,dc])=>{const b=new Float32Array(4096);
  for(let i=0;i<b.length;i++){let x=dc||0;parts.forEach((a,k)=>x+=a*Math.sin(6.283185307*f*(k+1)*i/rate+k));
    b[i]=.1*x+(noise||0)*(Math.random()*2-1)}
  return pitchOf(b,rate)}"""
VOICE = [1, .7, .5, .35, .2, .1]
WEAK_FIRST = [.25, 1, .6, .8, .3, .4, .2]          # a low note whose second overtone is loudest
REEDS = [1 / n for n in range(1, 20)]


@pytest.mark.parametrize("rate", [44100, 48000])
@pytest.mark.parametrize("parts", [[1], VOICE, WEAK_FIRST, REEDS], ids=["sine", "voice", "weak-first", "reeds"])
def test_pitch_is_right_to_two_cents_with_no_octave_errors(page, rate, parts):
    for f in (70, 87.3, 110, 146.8, 196, 233.1, 261.63, 329.6, 440, 587.3, 698.5, 880, 1000):
        got = page.evaluate(TONE, [f, parts, rate])
        assert got and abs(cents_between(got, f)) < 2, (f, got)


def test_pitch_survives_some_room_noise_and_an_offset(page):
    for f in (98, 220, 440):
        got = page.evaluate(TONE, [f, VOICE, 48000, .02, 1])
        assert got and abs(cents_between(got, f)) < 5, (f, got)


@pytest.mark.parametrize("f,parts,noise,dc", [(220, [0], 0, 0), (220, [0], 0, 3), (220, [.01], 0, 0), (1500, [1], 0, 0), (2400, [1], 0, 0)],
                         ids=["silence", "offset", "too-quiet", "too-high", "far-too-high"])
def test_no_pitch(page, f, parts, noise, dc):
    assert page.evaluate(TONE, [f, parts, 48000, noise, dc]) == 0


def test_noise_has_no_pitch(page):
    for _ in range(20):
        assert page.evaluate(TONE, [220, [0], 48000, .3]) == 0


# ---------- the tuner ----------
# A microphone that hears one steady tone. window.mic holds what was asked for and the track handed over.
MIC = """f=>{const c=new AudioContext(),o=c.createOscillator(),g=c.createGain(),out=c.createMediaStreamDestination();
  o.type='sawtooth';o.frequency.value=f;g.gain.value=.1;o.connect(g).connect(out);if(f)o.start();
  window.mic={asked:[],track:out.stream.getTracks()[0],osc:o};
  navigator.mediaDevices.getUserMedia=async w=>{mic.asked.push(w);return out.stream}}"""


def tuner(page, f):
    page.evaluate(MIC, f)
    settings(page)
    return page.locator("#listen")


def wait_heard(page, note):
    page.wait_for_function("n=>document.getElementById('heard').textContent===n", arg=note)


@pytest.mark.parametrize("f,note,off", [(446, "A", "23 cents sharp"), (155, "D♯", "6 cents flat"), (440, "A", "in tune")])
def test_the_tuner_names_the_note_and_how_far_off_it_is(page, f, note, off):
    tuner(page, f).click()
    wait_heard(page, note)
    assert off in page.locator("#heardby").inner_text()
    assert f"{f}.0 Hz" in page.locator("#heardby").inner_text()


def test_the_microphone_is_asked_for_only_on_the_press_and_unprocessed(page):
    listen = tuner(page, 440)
    page.wait_for_timeout(200)
    assert page.evaluate("mic.asked") == []
    listen.click()
    wait_heard(page, "A")
    assert page.evaluate("mic.asked") == [
        {"audio": {"echoCancellation": False, "noiseSuppression": False, "autoGainControl": False}}]


def test_sa_can_be_set_from_what_is_heard(page):
    listen = tuner(page, 142)                       # C sharp (138.59), 42 cents sharp
    assert page.locator("#usepitch").is_disabled()
    listen.click()
    wait_heard(page, "C♯")
    page.locator("#usepitch").click()
    assert saved(page)["sa"] == 1
    assert saved(page)["cents"] == pytest.approx(42, abs=1)


def test_stop_releases_the_microphone(page):
    listen = tuner(page, 440)
    listen.click()
    wait_heard(page, "A")
    assert listen.inner_text() == "Stop tuner"
    listen.click()
    assert page.evaluate("mic.track.readyState") == "ended"
    assert listen.inner_text() == "Start tuner"


def test_leaving_settings_releases_the_microphone(page):
    listen = tuner(page, 440)
    listen.click()
    wait_heard(page, "A")
    page.evaluate("location.hash='#learn'")
    page.wait_for_function("mic.track.readyState==='ended'")


def test_stopping_before_permission_is_given_releases_the_microphone(page):
    listen = tuner(page, 440)
    page.evaluate("""()=>{const give=navigator.mediaDevices.getUserMedia;
      navigator.mediaDevices.getUserMedia=w=>new Promise(r=>window.allow=()=>r(give(w)))}""")
    listen.click()
    listen.click()
    page.evaluate("allow()")
    page.wait_for_function("mic.track.readyState==='ended'")
    assert listen.inner_text() == "Start tuner"


def test_the_tuner_stops_when_the_system_takes_the_microphone_away(page):
    listen = tuner(page, 440)
    listen.click()
    wait_heard(page, "A")
    page.evaluate("mic.track.dispatchEvent(new Event('ended'))")
    assert listen.inner_text() == "Start tuner"


@pytest.mark.parametrize("error,says", [("NotAllowedError", "blocked"), ("NotFoundError", "No microphone"), ("AbortError", "didn’t start")])
def test_a_refused_or_missing_microphone_is_explained(page, error, says):
    listen = tuner(page, 440)
    page.evaluate("n=>navigator.mediaDevices.getUserMedia=async()=>{throw new DOMException('',n)}", error)
    listen.click()
    page.wait_for_function("s=>document.getElementById('micsays').textContent.includes(s)", arg=says)
    assert listen.inner_text() == "Start tuner"


def test_a_page_that_may_not_use_the_microphone_is_explained(page):
    # Browsers leave mediaDevices out on http:// pages.
    listen = tuner(page, 440)
    page.evaluate("Object.defineProperty(navigator,'mediaDevices',{value:undefined})")
    listen.click()
    assert "https://" in page.locator("#micsays").inner_text()


def test_silence_shows_no_note(page):
    tuner(page, 0).click()
    page.wait_for_timeout(800)
    assert page.locator("#heard").inner_text() == "–"
    assert page.locator("#usepitch").is_disabled()


def test_iphone_audio_is_switched_to_allow_the_microphone_and_back(page):
    listen = tuner(page, 440)
    page.evaluate("""()=>{Object.defineProperty(navigator,'audioSession',{value:{type:'auto'}});
      const give=navigator.mediaDevices.getUserMedia;
      navigator.mediaDevices.getUserMedia=w=>{mic.session=navigator.audioSession.type;return give(w)}}""")
    listen.click()
    wait_heard(page, "A")
    assert page.evaluate("mic.session") == "play-and-record"
    listen.click()
    assert page.evaluate("navigator.audioSession.type") == "playback"
