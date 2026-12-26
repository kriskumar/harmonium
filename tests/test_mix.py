"""Rebalancing a finished recording on the Mix tab."""
import pytest

from test_voice_recording import MIC, app, key, take  # noqa: F401

HEAR = """async([sel,f,from,to])=>{const b=await(await fetch(document.querySelector(sel).href)).arrayBuffer(),a=await new OfflineAudioContext(2,1,48000).decodeAudioData(b);
  const d=a.getChannelData(0);return{secs:a.duration,ch:a.numberOfChannels,at:level(d.subarray(d.length*(from??.3)|0,d.length*(to??.8)|0),a.sampleRate,f)}}"""
C = 261.63


def hear(app, sel, f):
    return app.evaluate(HEAR, [sel, f])


def part(app, name, value):
    app.fill(f"#mparts [data-part={name}] input", str(value))


def save(app):
    n = app.locator("#mixes li").count()
    app.click("#msave")
    app.wait_for_function("n=>document.querySelectorAll('#mixes li').length>n", arg=n)


def test_says_what_to_do_before_there_is_a_recording(app):
    app.click("#tabMix")
    app.wait_for_selector("#mixnone")
    assert app.locator("#mixer").is_hidden()


def test_a_saved_mix_is_the_same_until_a_slider_moves(app):
    take(app, ms=3000)
    app.click("#takes [data-mix]")
    app.wait_for_selector("#mixer")
    save(app)
    for f in (C, MIC):
        was, now = hear(app, "#takes a", f), hear(app, "#mixes a", f)
        assert now["at"] == pytest.approx(was["at"], rel=.2), f
        assert abs(now["secs"] - was["secs"]) < .3
    assert now["ch"] == 2


def test_each_slider_changes_only_its_part(app):
    take(app, ms=3000)
    app.click("#takes [data-mix]")
    save(app)
    music, voice = hear(app, "#mixes a", C)["at"], hear(app, "#mixes a", MIC)["at"]
    part(app, "rharm", 25)
    save(app)
    assert hear(app, "#mixes a", C)["at"] == pytest.approx(music / 4, rel=.05)
    assert hear(app, "#mixes a", MIC)["at"] == pytest.approx(voice, rel=.05)
    app.click("#mback")
    part(app, "miclevel", 0)
    save(app)
    assert hear(app, "#mixes a", MIC)["at"] < voice / 100
    assert hear(app, "#mixes a", C)["at"] == pytest.approx(music, rel=.05)
    assert app.locator("#mixes li").count() == 3


def test_playing_follows_the_sliders_and_stops(app):
    take(app, ms=4000)
    key(app, "keyup")
    app.click("#takes [data-mix]")
    app.click("#mplay")
    app.wait_for_function("+document.querySelector('#mpos').value>1.2")
    assert app.evaluate(f"toneIn(speaker,{MIC})") > .02
    part(app, "miclevel", 0)
    app.wait_for_timeout(1000)
    assert app.evaluate(f"toneIn(speaker,{MIC})") < .002
    app.wait_for_function("document.querySelector('#mplay').textContent==='Play'")
    app.click("#mplay")
    app.click("#tabHelp")
    app.wait_for_function("document.querySelector('#mplay').textContent==='Play'")


def test_a_long_recording_joins_without_gaps_and_can_shift(app):
    """Longer than two pieces, saved with the voice moved earlier: the music starts later by that much."""
    app.click("#vrec")
    app.wait_for_function("document.querySelector('#vrec').textContent==='Stop recording'")
    app.wait_for_timeout(700)
    key(app)
    app.wait_for_timeout(3000)
    app.click("#vrec")
    app.wait_for_selector("#takes [data-mix]")
    app.evaluate("document.querySelector('#takes [data-mix]').click()")
    look = """async f=>{const b=await(await fetch(document.querySelector('#mixes a').href)).arrayBuffer(),a=await new OfflineAudioContext(2,1,48000).decodeAudioData(b),d=a.getChannelData(0),r=a.sampleRate,n=r*.02|0,v=[],w=[];
      for(let i=0;i+n<d.length;i+=n/4|0){v.push(level(d.subarray(i,i+n),r,261.63));w.push(level(d.subarray(i,i+n),r,f))}
      const top=Math.max(...v),usual=[...w].sort((a,b)=>a-b)[w.length>>1],step=(n/4|0)/r;
      // the sound just around the first two joins
      const mid=[1,2].flatMap(k=>{const i=Math.round(k*65536/apps[0].sampleRate/step);return w.slice(i-5,i+3)});return{start:v.findIndex(x=>x>top*.4)*(n/4|0)/r*1000,low:Math.min(...mid)/usual}}"""
    part(app, "miclevel", 0)
    save(app)
    first = app.evaluate(look, MIC)["start"]
    part(app, "early", 300)
    save(app)
    assert 270 < app.evaluate(look, MIC)["start"] - first < 330
    part(app, "miclevel", 50)
    part(app, "rharm", 0)
    save(app)
    assert app.evaluate(look, MIC)["low"] > .8


def test_music_only_and_deleting(app):
    take(app, "#vrecmusic", ms=1500)
    app.click("#takes [data-mix]")
    assert app.locator("#mparts [data-part=miclevel]").is_hidden() and app.locator("#mparts [data-part=early]").is_hidden()
    assert app.locator("#mparts [data-part=rdrum]").is_hidden()
    save(app)
    app.click("#tabPlay")
    app.click("#takes [data-del]")
    app.click("#takes [data-del]")
    app.click("#tabMix")
    app.wait_for_selector("#mixnone")
    assert app.locator("#mixes li").is_visible()


def test_the_newest_recording_comes_first(app):
    take(app, ms=1500)
    assert app.locator("#takes [data-mix]").count() == 1
    app.click("#takes [data-mix]")
    app.click("#tabPlay")
    take(app, ms=1500)
    app.click("#tabMix")
    assert app.locator("#mtake option").count() == 2
    assert app.locator("#mtake option").first.inner_text().startswith("Recording 2")


@pytest.mark.parametrize("size", [(320, 700), (390, 844), (1280, 900)])
def test_fits(app, size):
    app.set_viewport_size({"width": size[0], "height": size[1]})
    take(app, ms=1300)
    app.click("#takes [data-mix]")
    assert app.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert app.evaluate("[...document.querySelectorAll('nav a')].every(a=>a.getBoundingClientRect().right<=innerWidth)")
