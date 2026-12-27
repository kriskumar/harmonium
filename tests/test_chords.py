"""The Chords tab: all the bhajans of the chord book, moved to any Sa, stepped through or played along."""
import json

import pytest


@pytest.fixture
def tab(page, base):
    page.goto(base + "#chords")
    page.wait_for_selector("#sheet li")
    return page


def lit(page):
    return page.evaluate("[...document.querySelectorAll('#keys .on')].map(k=>+k.dataset.m)")


def names(page):
    return page.evaluate("[...document.querySelectorAll('#chordset button')].map(b=>b.firstChild.data)")


def test_every_bhajan_draws(tab):
    values = tab.evaluate("[...document.querySelector('#bhajan').options].map(o=>o.value)")
    assert values == [str(n) for n in range(1, 401) if n != 54]     # the book prints 53/54 as one
    bad = tab.evaluate("""values=>values.filter(v=>{const s=document.querySelector('#bhajan');s.value=v;s.dispatchEvent(new Event('change'));
      const q=x=>[...document.querySelectorAll(x)];
      return q('#sheet li').length<2||!q('#chordset button').length||q('#chordset button').some(b=>/undefined|NaN/.test(b.textContent))||/[\\[\\]{}]|undefined/.test(document.querySelector('#chording').textContent)})""", values)
    assert bad == []


def test_the_words_are_whole_around_the_chords(tab):
    words = "[...document.querySelectorAll('#sheet li')][0].querySelectorAll('.word')"
    assert tab.evaluate(f"[...{words}].map(w=>[...w.querySelectorAll('.bit>span:last-child')].map(x=>x.textContent).join('')).join(' ')") == "Anātha Bandho Sāī Prabho"


def test_the_books_key_gives_the_books_chords(tab):
    tab.click("#cbook")
    assert tab.input_value("#sa") == "10"
    assert names(tab) == ["A♯m", "F", "D♯m", "D♯dim", "F♯", "A♯"]
    tab.click("#cnext")
    assert sorted(m % 12 for m in lit(tab)) == [1, 5, 10]


def test_chords_follow_sa(tab):
    tab.select_option("#bhajan", "17")
    assert names(tab) == ["C", "F", "E", "G"]
    tab.select_option("#sa", "2")
    assert names(tab) == ["D", "G", "F♯", "A"]


def test_stepping_holds_one_chord_at_a_time(tab):
    tab.click("#cnext")
    assert lit(tab) == [55, 60, 63]
    tab.keyboard.press("ArrowRight")
    assert lit(tab) == [55, 59, 62]
    tab.click("#cback")
    assert lit(tab) == [55, 60, 63]
    tab.click("#quiet")
    assert lit(tab) == []


def test_tapping_a_chord_holds_it_and_tapping_again_stops_it(tab):
    b = tab.locator("#sheet button").nth(2)
    b.click()
    assert lit(tab) == [53, 56, 60]
    b.click()
    assert lit(tab) == []
    tab.locator("#chordset button").nth(1).click()
    assert lit(tab) == [55, 59, 62]


def test_fewer_chords_and_drone(tab):
    every = tab.locator("#sheet button").count()
    tab.select_option("#bset", "few")
    assert tab.locator("#sheet button").count() == every - 2   # the two bracketed chords
    tab.select_option("#bset", "drone")
    assert names(tab) == ["C5"]
    tab.click("#cnext")
    assert lit(tab) == [55, 60]
    tab.select_option("#bhajan", "16")                       # the book gives this one no drone
    assert tab.input_value("#bset") == "all"
    assert tab.locator("#bset option[value=drone]").is_disabled()


def test_triple_time_brings_dadra(tab):
    tab.select_option("#bhajan", "35")
    assert tab.input_value("#taal") == "Dadra"
    tab.select_option("#bhajan", "36")
    assert tab.input_value("#taal") == "Keherwa"


WATCH = """()=>{window.seen=[];let was='';const go=()=>{const k=[...document.querySelectorAll('#keys .on')].map(k=>k.dataset.m).join();
 if(k!==was){was=k;seen.push([performance.now(),k])}requestAnimationFrame(go)};go()}"""


@pytest.mark.parametrize("beat", [False, True])
def test_play_along_keeps_time_and_stops_at_the_end(tab, beat):
    tab.select_option("#bhajan", "11")                       # three lines
    tab.locator('.speed[data-speed="chords"] input').evaluate("e=>{e.value=480;e.dispatchEvent(new Event('input',{bubbles:true}))}")
    tab.select_option("#blen", "1")
    if beat:
        tab.click("#chording [data-back=tabla]")
    tab.evaluate(WATCH)
    tab.click("#cplay")
    tab.wait_for_function("document.querySelector('#cplay').textContent!=='Stop'", timeout=8000)
    seen = [s for s in tab.evaluate("seen") if s[1]]
    ends = tab.evaluate("seen.at(-1)")
    assert ends[1] == ""
    assert abs(ends[0] - seen[0][0] - 3000) < 150            # 24 beats at 480
    beats = [(t - seen[0][0]) / 125 for t, _ in seen]
    assert all(abs(b - round(b)) < .45 for b in beats), beats
    assert seen[0][1] == "55,60,64"


def test_changing_the_taal_or_sa_while_playing(tab):
    tab.click("#cplay")
    tab.wait_for_function("document.querySelectorAll('#keys .on').length>0")
    tab.evaluate("()=>{const t=document.querySelector('#taal');t.value='Teental';t.dispatchEvent(new Event('change',{bubbles:true}))}")
    assert tab.inner_text("#cplay") == "Stop"
    tab.select_option("#sa", "3")
    assert tab.inner_text("#cplay") == "Play the chords"
    assert lit(tab) == []


def test_a_chord_carries_on_when_the_tab_changes_and_the_choice_is_remembered(tab):
    tab.select_option("#bhajan", "20")
    tab.click("#cnext")
    was = lit(tab)
    tab.click("#tabBacking")
    assert lit(tab) == was
    tab.reload()
    assert json.loads(tab.evaluate("localStorage.harmonium"))["bhajan"] == 20
    tab.click("#tabChords")
    assert tab.input_value("#bhajan") == "20"


def test_the_whole_chord_shows_on_a_phone(tab):
    tab.set_viewport_size({"width": 390, "height": 844})
    tab.click("#cnext")
    assert tab.evaluate("""[...document.querySelectorAll('#keys .on')].every(k=>{const r=k.getBoundingClientRect(),b=document.querySelector('#keys').getBoundingClientRect();
      return r.left>=b.left-1&&r.right<=b.right+1&&r.width>0})""")
    assert tab.evaluate("document.documentElement.scrollWidth<=innerWidth")


def tap_through(page, beats, bpm=240):
    """Tap the given counts, in time with the running tabla."""
    page.locator('.speed[data-speed="chords"] input').evaluate("(e,v)=>{e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))}", bpm)
    page.click("#ctap")
    assert page.locator("#tapping").is_visible()
    page.evaluate("""([beats,step])=>new Promise(done=>{const t0=performance.now()+80;const go=()=>{
      if(!beats.length)return done();
      if(performance.now()>=t0+beats[0]*step){beats.shift();document.querySelector('#taphere').dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,button:0}))}
      setTimeout(go,4)};go()})""", [beats, 60000 / bpm])


def test_tapped_timing_is_kept_and_played(tab):
    tab.select_option("#bhajan", "14")                       # three lines, one chord in all
    assert "guess" in tab.inner_text("#cfrom")
    tap_through(tab, [8, 14, 24, 32])
    assert "you tapped" in tab.inner_text("#cfrom")
    kept = json.loads(tab.evaluate("localStorage.harmonium"))["ctimes"]["14"]
    assert kept == {"lead": 0, "cycle": 8, "lines": [[6, 0], [10], [8]]}
    assert tab.locator("#tapping").is_hidden()
    assert tab.evaluate("document.querySelector('#chording [data-back=tabla]').textContent") == "Tabla: off"
    tab.click("#cforget")
    assert "guess" in tab.inner_text("#cfrom")


def test_a_song_that_starts_before_sam(tab):
    tab.select_option("#bhajan", "11")
    # chords at 0 8 10 14 | the second line's start, then its chords | ...
    tap_through(tab, [6, 14, 16, 20, 22, 26, 30, 32, 36, 38, 42, 44, 46, 50, 54])
    kept = json.loads(tab.evaluate("localStorage.harmonium"))["ctimes"]["11"]
    assert kept["lead"] == -2
    assert kept["lines"] == [[16, 0, 8, 10, 14], [16, 4, 8, 10, 14], [16, 4, 6, 8, 12]]
    tab.click("#chording [data-back=tabla]")
    tab.evaluate(WATCH)
    tab.click("#cplay")
    tab.wait_for_function("seen.filter(s=>s[1]).length>=5", timeout=9000)
    seen = [s for s in tab.evaluate("seen") if s[1]]
    assert [round((t - seen[0][0]) / 250) for t, _ in seen][:5] == [0, 8, 10, 14, 20]


def test_cancelling_the_tapping_keeps_nothing(tab):
    tab.click("#ctap")
    tab.click("#taphere")
    tab.click("#tapstop")
    assert tab.locator("#tapping").is_hidden()
    assert lit(tab) == []
    assert "guess" in tab.inner_text("#cfrom")


def test_computer_keys_step_by_chord_and_by_line(tab):
    here = "[...document.querySelectorAll('#sheet button.on')].map(b=>b.dataset.line+'.'+b.dataset.c)[0]"
    tab.select_option("#bhajan", "11")
    tab.evaluate("document.activeElement.blur()")
    got = []
    for key in ["Space", "Space", "ArrowRight", "ArrowLeft", "ArrowDown", "Space", "ArrowUp", "ArrowUp", "ArrowDown", "ArrowDown", "ArrowDown"]:
        tab.keyboard.press(key)
        got.append(tab.evaluate(here))
    assert got == ["0.0", "0.1", "0.2", "0.1", "1.0", "1.1", "1.0", "0.0", "1.0", "2.0", "0.0"]
    tab.keyboard.press("Home")
    assert lit(tab) == []
    tab.click("#cnext")                                      # a click does not take the keys away
    tab.keyboard.press("Space")
    assert tab.evaluate(here) == "0.1"


def test_quick_presses_all_count(tab):
    tab.evaluate("""()=>{for(let i=0;i<9;i++)document.querySelector('#cnext').dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,button:0}));
      for(let i=0;i<4;i++)document.querySelector('#cback').dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,button:0}))}""")
    assert tab.evaluate("[...document.querySelectorAll('#sheet button')].findIndex(b=>b.classList.contains('on'))") == 4


@pytest.mark.parametrize("size", [(390, 844), (320, 568), (740, 360), (1280, 800)])
def test_the_keys_and_the_line_stay_in_view(tab, size):
    tab.set_viewport_size({"width": size[0], "height": size[1]})
    tab.select_option("#bhajan", "13")                       # with its raga's buttons
    tab.emulate_media(reduced_motion="reduce")
    for _ in range(tab.locator("#sheet button").count()):
        tab.click("#cnext")
        tab.wait_for_timeout(20)
        assert tab.evaluate("""()=>{const q=s=>document.querySelector(s).getBoundingClientRect(),n=q('#sheet .now'),k=q('#box'),c=q('#cstep');
          return k.top>=-20&&n.top>=k.bottom-1&&n.bottom<=c.top+1}""")
    assert tab.evaluate("document.documentElement.scrollWidth<=innerWidth")


def options(page):
    return page.evaluate("[...document.querySelector('#bhajan').options].map(o=>o.value)")


def test_a_bhajan_brings_its_raga_to_the_top(tab):
    tab.select_option("#bhajan", "13")
    assert tab.inner_text("#braga") == "Raga: Malkauns"
    assert tab.input_value("#raga") == "r:Malkauns"
    tab.select_option("#raga", "")
    assert "Malkauns" in tab.inner_text("#bshow")
    tab.click("#bshow")
    assert tab.input_value("#raga") == "r:Malkauns"
    assert tab.locator("#bshow").is_hidden()


def test_only_the_raga_at_the_top(tab):
    tab.select_option("#bhajan", "13")
    tab.click("#bonly")
    first = options(tab)
    assert "13" in first and "30" in first and "9" not in first
    tab.select_option("#raga", "r:Yaman")
    assert "10" in options(tab) and "30" not in options(tab)
    tab.click("#bonly")
    assert len(options(tab)) == 399


def test_finding_a_bhajan_by_words_or_number(tab):
    tab.fill("#bfind", "ayodhya shiromani")
    assert "17" in options(tab) and len(options(tab)) < 5
    tab.press("#bfind", "Enter")
    assert tab.input_value("#bhajan") == "17"
    assert tab.input_value("#bfind") == ""
    tab.fill("#bfind", "bhoomi zzz")
    assert "none found" in tab.inner_text("#bcount")
    assert tab.input_value("#bhajan") == "17"
    tab.fill("#bfind", "54")
    assert options(tab)[-1] == "53"
    tab.fill("#bfind", "38")
    tab.press("#bfind", "Enter")
    assert tab.input_value("#bhajan") == "38"


def test_the_other_chords_in_a_note_follow_sa(tab):
    tab.select_option("#bhajan", "12")                       # the book: B A E B, in F sharp
    tab.select_option("#sa", "6")
    assert "B A E B" in tab.inner_text("#alsotry")
    tab.select_option("#sa", "0")
    assert "F D♯ A♯ F" in tab.inner_text("#alsotry")


def test_unusual_chords(tab):
    tab.select_option("#bhajan", "215")
    tab.click("#cbook")
    assert "D♯aug" in names(tab)


def test_the_pakad_and_sapat_taan_of_the_bhajans_raga(tab):
    tab.select_option("#bhajan", "13")                       # Malkauns
    assert tab.evaluate("[...document.querySelectorAll('#cquick [data-hear]')].map(b=>b.textContent)") == ["▸ Pakad", "▸ Sapat taan"]
    for part in ["-4", "-5"]:
        b = tab.locator(f"#cquick [data-hear='{part}']")
        b.click()
        assert b.inner_text() == "Stop"
        tab.wait_for_function("document.querySelectorAll('#keys .on').length===1&&document.querySelector('#cphrases i.on')")
        b.click()
        assert lit(tab) == []
        assert "Stop" not in tab.inner_text("#cquick")
    tab.locator("#cquick [data-hear='-5']").click()
    tab.click("#cnext")                                      # stepping on takes over
    assert len(lit(tab)) == 3
    assert "Stop" not in tab.inner_text("#cquick")
    tab.select_option("#raga", "")
    assert tab.locator("#cquick").is_hidden()
    assert tab.locator("#cragas").is_hidden()


def test_a_crowded_line_plays_every_chord(tab):
    tab.select_option("#bhajan", "353")                      # ten chords in its third line
    tab.select_option("#blen", "1")
    tab.evaluate("""()=>{window.seen=[];const go=()=>{const b=document.querySelector('#sheet button.on');if(b){const k=b.dataset.line+'.'+b.dataset.c;if(seen.at(-1)!==k)seen.push(k)}requestAnimationFrame(go)};go()}""")
    tab.locator('.speed[data-speed="chords"] input').evaluate("e=>{e.value=360;e.dispatchEvent(new Event('input',{bubbles:true}))}")
    tab.click("#cplay")
    tab.wait_for_function("document.querySelector('#cplay').textContent!=='Stop'", timeout=20000)
    assert tab.evaluate("seen") == tab.evaluate("[...document.querySelectorAll('#sheet button')].map(b=>b.dataset.line+'.'+b.dataset.c)")


def test_chord_position(tab):
    tab.select_option("#bhajan", "17")                       # C, F, E, G on C
    tab.locator("#chordset button").nth(0).click()
    assert lit(tab) == [55, 60, 64]
    keys = {}
    for where in ["low", "high", "rise"]:
        tab.select_option("#cpos", where)
        keys[where] = []
        for i in [0, 1, 3]:
            tab.click("#quiet") if tab.locator("#quiet").is_visible() else None
            tab.locator("#chordset button").nth(i).click()
            keys[where].append(lit(tab))
    assert keys["low"] == [[55, 60, 64], [53, 57, 60], [55, 59, 62]]
    assert keys["high"] == [[k + 12 for k in c] for c in keys["low"]]
    assert keys["rise"] == [[60, 64, 67], [65, 69, 72], [67, 71, 74]]


def test_a_held_chord_moves_and_the_place_is_kept(tab):
    tab.click("#cnext")
    tab.click("#cnext")
    was = tab.inner_text("#cnext")
    tab.select_option("#cpos", "high")
    assert lit(tab) == [67, 71, 74]
    assert tab.inner_text("#cnext") == was
    tab.reload()
    assert tab.input_value("#cpos") == "high"


@pytest.mark.parametrize("where", ["low", "high", "rise"])
def test_the_whole_chord_shows_on_a_phone_in_every_position(tab, where):
    tab.set_viewport_size({"width": 320, "height": 568})
    tab.select_option("#cpos", where)
    for sa in ["0", "6", "7", "11"]:
        tab.select_option("#sa", sa)
        for i in range(tab.locator("#chordset button").count()):
            tab.locator("#chordset button").nth(i).click()
            assert len(lit(tab)) == 3
            assert tab.evaluate("""[...document.querySelectorAll('#keys .on')].every(k=>{const r=k.getBoundingClientRect(),b=document.querySelector('#keys').getBoundingClientRect();
              return r.left>=b.left-1&&r.right<=b.right+1&&r.width>0})"""), (sa, i)


def test_pakad_and_sapat_taan_have_their_own_speeds(tab):
    tab.select_option("#bhajan", "13")
    says = "[...document.querySelectorAll('#cquick output')].map(o=>o.textContent)"
    assert tab.evaluate(says) == ["140 bpm", "140 bpm"]
    tab.click("[aria-label='Sapat taan slower by 5'] >> nth=0")
    tab.click("#cquick [aria-label='Pakad faster by 5']")
    tab.click("#cquick [aria-label='Pakad faster by 5']")
    assert tab.evaluate(says) == ["150 bpm", "135 bpm"]
    assert tab.locator("#cragas .speed[data-speed=taan] output").inner_text().startswith("135 bpm")
    assert tab.locator("#cragas .speed[data-speed=raga] output").inner_text().startswith("150 bpm")
    tab.reload()
    assert tab.evaluate(says) == ["150 bpm", "135 bpm"]


def test_an_older_save_keeps_the_sapat_taans_speed(tab):
    tab.evaluate("()=>{const s=JSON.parse(localStorage.harmonium||'{}');s.speeds={raga:90};s.raga='r:Yaman';localStorage.harmonium=JSON.stringify(s)}")
    tab.reload()
    assert tab.evaluate("[...document.querySelectorAll('#cquick output')].map(o=>o.textContent)") == ["90 bpm", "90 bpm"]


def strings(page):
    return page.evaluate("[...document.querySelectorAll('#strings li')].map(x=>x.textContent)")


MA, NI, PA = "m\u0323", "N\u0323", "P\u0323"


def pick(page, menu, value):
    page.evaluate("([m,v])=>{const s=document.querySelector(m);s.value=v;s.dispatchEvent(new Event('change',{bubbles:true}))}", [menu, value])


def test_the_tanpura_goes_by_the_bhajans_raga(tab):
    pick(tab, "#bhajan", "195")                                # close to Malkauns, which has no Pa
    assert strings(tab)[0] == MA and "Ma, to suit this bhajan" in tab.inner_text("#btan")
    pick(tab, "#raga", "r:Yaman")                              # other keys to look at: the song is still the same
    assert strings(tab)[0] == MA
    tab.click("#tabBacking")
    assert strings(tab)[0] == MA
    pick(tab, "#raga", "r:Marwa")
    assert strings(tab)[0] == NI
    tab.click("#tabChords")
    tab.wait_for_function("document.querySelector('#strings li').textContent==='m\u0323'")
    tab.click("#tabPlay")
    tab.wait_for_function("document.querySelector('#strings li').textContent!=='m\u0323'")
    assert strings(tab)[0] == NI


def test_the_tanpura_suits_the_bhajan_when_the_page_opens(tab):
    pick(tab, "#bhajan", "195")
    pick(tab, "#raga", "")
    tab.reload()
    assert tab.input_value("#raga") == "" and strings(tab)[0] == MA


def test_ragas_without_pa_that_the_menu_lacks(tab):
    pick(tab, "#bhajan", "236")                                # Sriranjani
    assert strings(tab)[0] == MA
    pick(tab, "#bhajan", "17")                                 # Maand
    assert strings(tab)[0] == PA


def test_a_string_chosen_by_hand_stays(tab):
    pick(tab, "#tone1", "7")
    pick(tab, "#bhajan", "195")
    assert strings(tab)[0] == PA and "your own choice" in tab.inner_text("#btan")


def test_a_sounding_tanpura_changes_with_the_bhajan(tab):
    pick(tab, "#bhajan", "9")
    tab.evaluate("()=>{const s=AudioBufferSourceNode.prototype.start;window.plucks=[];AudioBufferSourceNode.prototype.start=function(...a){if(this.buffer?.length===143325)plucks.push(this.playbackRate.value*98);return s.apply(this,a)};document.querySelector('[data-start=tanpura]').click()}")
    tab.wait_for_function("plucks.length>1")
    tab.evaluate("plucks.length=0")
    pick(tab, "#bhajan", "195")
    tab.wait_for_function("plucks.length>0")
    assert tab.evaluate("plucks[0]") == pytest.approx(130.81 * 4 / 3 / 2, rel=.01)     # Ma below middle C's Sa
