"""Recording the voice with the music. The microphone is a steady tone between the harmonium's overtones."""
import re

import pytest

MIC = 3008  # Hz: between the 11th and 12th overtones of middle C

SETUP = """
const real=AudioContext;window.apps=[];
window.AudioContext=class extends real{constructor(...a){super(...a);apps.push(this)}};
window.asked=[];window.tracks=[];window.micLoud=.2;
// Listen to whatever reaches the speakers and whatever is sent to be recorded.
const join=AudioNode.prototype.connect;
AudioNode.prototype.connect=function(to,...r){
  if(to===this.context.destination){const a=window.speaker=this.context.createAnalyser();a.fftSize=32768;join.call(this,a)}
  if(to instanceof MediaStreamAudioDestinationNode&&apps.includes(this.context)){const a=window.mixed=this.context.createAnalyser();a.fftSize=32768;join.call(this,a)}
  return join.call(this,to,...r)};
navigator.mediaDevices.getUserMedia=async c=>{
  asked.push(c);if(window.refuse)throw new DOMException('no',window.refuse);
  if(window.wait)await new Promise(r=>window.allow=r);
  const x=new real(),o=x.createOscillator(),g=window.micGain=x.createGain(),d=x.createMediaStreamDestination();
  o.frequency.value=%d;g.gain.value=micLoud;join.call(o,g);join.call(g,d);o.start();tracks.push(...d.stream.getTracks());return d.stream};
window.made=[];window.gone=[];
const mk=URL.createObjectURL,rv=URL.revokeObjectURL;
URL.createObjectURL=b=>{const u=mk.call(URL,b);made.push(u);return u};URL.revokeObjectURL=u=>{gone.push(u);rv.call(URL,u)};
window.level=(d,rate,f)=>{let a=0,b=0;for(let i=0;i<d.length;i++){const w=2*Math.PI*f*i/rate;a+=d[i]*Math.cos(w);b+=d[i]*Math.sin(w)}return 2*Math.hypot(a,b)/d.length};
window.toneIn=(an,f)=>{const d=new Float32Array(an.fftSize);an.getFloatTimeDomainData(d);return level(d,an.context.sampleRate,f)};
window.decode=async i=>{const b=await(await fetch(document.querySelectorAll('#takes a')[i].href)).arrayBuffer();
  return{size:b.byteLength,audio:await new real().decodeAudioData(b)}};
window.levels=async i=>{const {size,audio:a}=await decode(i),d=a.getChannelData(0),m=d.subarray(d.length>>2,(d.length>>2)*3);
  return{size,secs:a.duration,music:level(m,a.sampleRate,261.63),mic:level(m,a.sampleRate,%d)}};
""" % (MIC, MIC)


@pytest.fixture
def app(page):
    page.add_init_script(SETUP)
    page.reload()
    return page


def key(app, kind="keydown"):
    app.evaluate("k=>dispatchEvent(new KeyboardEvent(k,{code:'KeyQ',key:'q',bubbles:true}))", kind)


def take(app, button="#vrec", ms=1500):
    n = app.locator("#takes li").count()
    key(app)
    app.click(button)
    app.wait_for_function("document.querySelector('#vrec').textContent==='Stop recording'")
    app.wait_for_timeout(ms)
    app.click("#vrec")
    app.wait_for_function("n=>document.querySelectorAll('#takes li').length>n", arg=n)
    key(app, "keyup")


def test_voice_and_music_are_both_recorded(app):
    assert app.evaluate("asked.length") == 0
    take(app)
    r = app.evaluate("levels(0)")
    assert r["size"] > 1000 and r["secs"] > 1
    assert r["music"] > .005 and r["mic"] > .1, r
    assert app.evaluate("asked") == [{"audio": {"echoCancellation": False, "noiseSuppression": False, "autoGainControl": False}}]


def test_voice_never_reaches_the_speakers(app):
    key(app)
    app.click("#vrec")
    app.wait_for_timeout(1200)
    assert app.evaluate(f"toneIn(mixed,{MIC})") > .1
    assert app.evaluate("toneIn(speaker,261.63)") > .005
    assert app.evaluate(f"toneIn(speaker,{MIC})") < .002


def test_music_only_needs_no_microphone(app):
    take(app, "#vrecmusic")
    r = app.evaluate("levels(0)")
    assert r["music"] > .005 and r["mic"] < .002, r
    assert app.evaluate("asked.length") == 0


def test_microphone_is_released_after_stop(app):
    take(app, ms=400)
    assert app.evaluate("tracks.map(t=>t.readyState)") == ["ended"]
    assert app.inner_text("#vrec") == "Record voice and music"


@pytest.mark.parametrize("name,words", [("NotAllowedError", "not allowed"), ("NotFoundError", "No microphone"), ("NotReadableError", "could not be used")])
def test_plain_message_when_the_microphone_fails(app, name, words):
    app.evaluate("n=>window.refuse=n", name)
    app.click("#vrec")
    app.wait_for_function("w=>document.querySelector('#vrecsays').textContent.includes(w)", arg=words)
    assert app.inner_text("#vrec") == "Record voice and music"
    assert app.is_enabled("#vrecmusic")


def test_plain_message_without_mediarecorder(app):
    app.evaluate("delete window.MediaRecorder")
    app.click("#vrec")
    assert "cannot record" in app.inner_text("#vrecsays")
    assert app.evaluate("asked.length") == 0


def test_stop_all_keeps_the_recording(app):
    app.click("#vrec")
    app.wait_for_timeout(600)
    app.click("#quiet")
    app.wait_for_selector("#takes li")
    assert app.evaluate("tracks[0].readyState") == "ended"


def test_stop_all_while_the_browser_asks_cancels(app):
    app.evaluate("window.wait=true")
    app.click("#vrec")
    app.click("#quiet")
    app.evaluate("allow()")
    app.wait_for_function("tracks[0]?.readyState==='ended'")
    assert app.inner_text("#vrec") == "Record voice and music"
    assert app.locator("#takes li").count() == 0


def test_unplugged_microphone_keeps_what_was_recorded(app):
    app.click("#vrec")
    app.wait_for_timeout(600)
    app.evaluate("tracks[0].dispatchEvent(new Event('ended'))")
    app.wait_for_selector("#takes li")
    assert "microphone stopped" in app.inner_text("#vrecsays")


def test_time_shows_while_recording(app):
    app.click("#vrecmusic")
    app.wait_for_function("document.querySelector('#vrectime').textContent==='0:01'")


def test_play_download_and_delete(app):
    take(app, ms=700)
    assert app.evaluate("(async()=>{const a=document.querySelector('#takes audio');await a.play();return !a.paused})()")
    app.focus("#takes audio")
    assert app.evaluate("document.querySelector('#takes audio').dispatchEvent(new KeyboardEvent('keydown',{code:'Space',bubbles:true,cancelable:true}))"), "Space belongs to the player"
    app.keyboard.press("Escape")
    assert app.evaluate("document.querySelector('#takes audio').paused")
    with app.expect_download() as d:
        app.click("#takes a")
    kind = app.evaluate("fetch(document.querySelector('#takes a').href).then(r=>r.blob()).then(b=>b.type)")
    ext = {"audio/mp4": "m4a", "audio/webm": "webm"}[kind.split(";")[0]]
    assert re.fullmatch(r"harmonium-[\d-]+\." + ext, d.value.suggested_filename)
    app.click("#takes [data-del]")
    assert app.inner_text("#takes [data-del]") == "Tap again to delete"
    app.click("#takes [data-del]")
    assert app.locator("#takes li").count() == 0
    assert app.evaluate("gone.at(-1)===made.at(-1)")


@pytest.mark.parametrize("kinds,ext", [(["audio/mp4"], "m4a"), (["audio/webm;codecs=opus"], "webm")])
def test_file_name_matches_the_type_the_browser_supports(app, kinds, ext):
    """Safari-like and older Chrome-like support."""
    app.evaluate("""k=>{window.MediaRecorder=class{static isTypeSupported(t){return k.includes(t)}
      constructor(s,o){this.mimeType=o.mimeType;this.state='inactive'}start(){this.state='recording'}
      stop(){this.state='inactive';setTimeout(()=>{this.ondataavailable({data:new Blob(['x'])});this.onstop()})}}}""", kinds)
    app.click("#vrecmusic")
    app.click("#vrec")
    assert app.get_attribute("#takes a", "download").endswith("." + ext)


def test_mic_level_changes_the_voice_and_is_remembered(app):
    app.fill("#miclevel", "0")
    app.reload()
    assert app.input_value("#miclevel") == "0"
    app.click("#vrec")
    app.wait_for_timeout(1000)
    assert app.evaluate(f"toneIn(mixed,{MIC})") < .002
    app.fill("#miclevel", "50")
    app.wait_for_timeout(1000)
    assert app.evaluate(f"toneIn(mixed,{MIC})") > .1


def test_bad_saved_values_fall_back(app):
    app.evaluate("localStorage.setItem('harmonium',JSON.stringify({miclevel:'x',early:null}))")
    app.reload()
    assert (app.input_value("#miclevel"), app.input_value("#early")) == ("50", "0")


def test_a_loud_voice_does_not_clip(app):
    app.evaluate("window.micLoud=.9")
    app.fill("#miclevel", "100")
    key(app)
    app.click("#vrec")
    app.wait_for_timeout(1000)
    peak = app.evaluate("(()=>{const d=new Float32Array(32768);mixed.getFloatTimeDomainData(d);return d.reduce((a,x)=>Math.max(a,Math.abs(x)),0)})()")
    assert .8 < peak <= 1


def gap(app, early):
    """How long after the voice the music begins in the recording, in ms, when both begin together."""
    app.evaluate("window.micLoud=0")
    app.fill("#early", str(early))
    app.click("#vrec")
    app.wait_for_timeout(700)
    app.evaluate("()=>{micGain.gain.value=.2;dispatchEvent(new KeyboardEvent('keydown',{code:'KeyQ',key:'q'}))}")
    app.wait_for_timeout(1000)
    app.click("#vrec")
    app.wait_for_selector("#takes li")
    return app.evaluate("""async f=>{const {audio:a}=await decode(0),d=a.getChannelData(0),r=a.sampleRate,n=Math.round(r*.02);
      const start=f=>{const v=[];for(let i=0;i+n<d.length;i+=n/4|0)v.push(level(d.subarray(i,i+n),r,f));const top=Math.max(...v);return v.findIndex(x=>x>top*.4)*(n/4|0)/r*1000};
      return start(261.63)-start(f)}""", MIC)


def test_voice_can_be_moved_earlier(app):
    first = gap(app, 0)
    app.reload()
    assert 240 < gap(app, 300) - first < 360


def test_says_where_recordings_are_kept(app):
    words = app.inner_text("#voicerec")
    for w in ["headphones", "never uploaded", "lost when you close"]:
        assert w in words
    assert app.inner_text("#rec") == "Record keys only"


@pytest.mark.parametrize("size", [(320, 700), (390, 844), (1280, 900)])
def test_fits_the_screen(app, size):
    app.set_viewport_size({"width": size[0], "height": size[1]})
    take(app, ms=1300)
    assert app.evaluate("document.documentElement.scrollWidth<=innerWidth")


def test_the_bar_shows_the_voice(app):
    app.click("#vrec")
    app.wait_for_function("document.querySelector('#vmeter').value>.2")
    app.click("#vrec")
    assert app.locator("#vmeter").is_hidden()


def test_says_when_the_microphone_is_silent(app):
    app.evaluate("window.micLoud=0")
    app.click("#vrec")
    app.wait_for_function("document.querySelector('#vrecsays').textContent.includes('no sound yet')", timeout=6000)
    app.click("#vrec")
    app.wait_for_function("document.querySelector('#vrecsays').textContent.includes('no voice in it')")
    assert app.locator("#takes li").count() == 1


def test_sound_paused_by_the_microphone_comes_back(app):
    app.evaluate("""()=>{const g=navigator.mediaDevices.getUserMedia;navigator.mediaDevices.getUserMedia=async c=>{const s=await g(c);await apps[0].suspend();return s}}""")
    take(app)
    assert app.evaluate("levels(0)")["mic"] > .01


def test_says_why_when_the_recorder_will_not_start(app):
    app.evaluate("()=>{MediaRecorder.prototype.start=()=>{throw new DOMException('no','NotSupportedError')}}")
    app.click("#vrec")
    app.wait_for_function("document.querySelector('#vrecsays').textContent.includes('could not start (NotSupportedError)')")
    assert app.inner_text("#vrec") == "Record voice and music"


def test_an_insecure_page_says_so(app):
    app.evaluate("()=>{Object.defineProperty(navigator,'mediaDevices',{value:undefined});Object.defineProperty(window,'isSecureContext',{value:false})}")
    app.click("#vrec")
    assert "https://music.pranaapp.org" in app.inner_text("#vrecsays")


def test_a_phone_shares_the_file(app):
    app.evaluate("""()=>{const m=matchMedia;window.matchMedia=q=>q==='(pointer:coarse)'?{matches:true}:m(q);
      navigator.canShare=()=>true;navigator.share=async d=>{window.shared=d.files[0]}}""")
    take(app)
    app.click("#takes a")
    assert app.inner_text("#takes a") == "Save or share"
    assert app.evaluate("[shared.size>0,/^audio.(mp4|webm)$/.test(shared.type),/harmonium.*(m4a|webm)$/.test(shared.name)]") == [True, True, True]


def test_the_chords_tab_records_chords_and_voice(app):
    app.evaluate("location.hash='#chords'")
    assert "Record" in app.inner_text("#crec")
    app.click("#cnext")                                      # C minor in the first bhajan: G, C, E flat
    app.click("#crec")
    app.wait_for_function("document.querySelector('#crec').classList.contains('live')&&/0:0[1-9]/.test(document.querySelector('#crec').textContent)")
    app.wait_for_timeout(1000)
    app.click("#crec")
    app.wait_for_selector("#chording #takes li")
    got = app.evaluate("levels(0)")
    assert got["mic"] > .01 and got["music"] > .002
    app.evaluate("location.hash=''")
    app.wait_for_selector("#playing #takes li")


@pytest.mark.parametrize("size", [(320, 568), (390, 844), (740, 360)])
def test_the_record_button_fits_the_bar(app, size):
    app.set_viewport_size({"width": size[0], "height": size[1]})
    app.evaluate("location.hash='#chords'")
    assert app.evaluate("[...document.querySelectorAll('#cstep button')].every(b=>{const r=b.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.width>=44})")
    assert app.evaluate("document.documentElement.scrollWidth<=innerWidth")


def test_the_voice_starts_well_above_a_chord(app):
    app.evaluate("window.micLoud=.05")                       # a quiet singer
    app.evaluate("location.hash='#chords'")
    app.click("#cnext")
    app.click("#crec")
    app.wait_for_function("/0:0[2-9]/.test(document.querySelector('#crec').textContent)")
    app.click("#crec")
    app.wait_for_selector("#takes li")
    got = app.evaluate("levels(0)")
    assert got["mic"] > 2 * got["music"], got


def test_each_part_has_its_own_level_in_the_recording(app):
    app.evaluate("window.micLoud=0")
    key(app)
    app.click("#vrec")
    app.wait_for_timeout(1300)
    was, heard = app.evaluate("[toneIn(mixed,261.63),toneIn(speaker,261.63)]")
    app.fill("#rharm", "100")
    app.wait_for_timeout(1000)
    louder, still = app.evaluate("[toneIn(mixed,261.63),toneIn(speaker,261.63)]")
    assert louder > 2.5 * was and .7 < still / heard < 1.4
    app.fill("#rharm", "0")
    app.wait_for_timeout(1000)
    assert app.evaluate("toneIn(mixed,261.63)") < was / 10
    app.reload()
    assert app.input_value("#rharm") == "0"


def test_the_volume_you_hear_does_not_change_the_recording(app):
    app.evaluate("()=>{const v=document.querySelector('#vol');v.value=0;v.dispatchEvent(new Event('input',{bubbles:true}))}")
    take(app)
    assert app.evaluate("levels(0)")["music"] > .005


def test_listening_through_a_speaker_removes_the_echo(app):
    app.select_option("#hear2", "speaker")
    app.click("#vrec")
    app.wait_for_function("asked.length===1")
    assert app.evaluate("asked[0].audio.echoCancellation") is True
    app.reload()
    assert app.input_value("#hear2") == "speaker"
