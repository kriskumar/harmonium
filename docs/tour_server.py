#!/usr/bin/env python3
"""Serves the app for the tour recording, and keeps the sound the page makes.

shot-scraper records only the picture. This server adds a small script to index.html, in what it
serves and not on disk, which copies everything sent to the speakers to POST /__sound.
It also gives the storyboard three helpers: tour.play, tour.pick and tour.finish.

    TOUR_SOUND=/some/folder python3 docs/tour_server.py 8434
"""
import http.server
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(os.environ["TOUR_SOUND"])

TAP = r"""<script>(()=>{
const post=(path,body)=>fetch(path,{method:'POST',body}),join=AudioNode.prototype.connect;
let rec,sent=Promise.resolve();
AudioNode.prototype.connect=function(to,...r){
  if(to instanceof AudioDestinationNode&&this.context instanceof AudioContext){
    const c=this.context;
    if(!c.tap){c.tap=c.createMediaStreamDestination();
      rec=new MediaRecorder(c.tap.stream,{mimeType:'audio/webm;codecs=opus',audioBitsPerSecond:256000});
      rec.onstart=()=>post('/__mark?sound',String(Date.now()));
      rec.ondataavailable=e=>{sent=sent.then(()=>post('/__sound',e.data))};
      const go=()=>{if(c.state==='running'&&rec.state==='inactive'){c.removeEventListener('statechange',go);rec.start(1000)}};
      c.addEventListener('statechange',go);go()}
    join.call(this,c.tap)}
  return join.call(this,to,...r)};
const wait=ms=>new Promise(f=>setTimeout(f,ms)),key=(t,code)=>dispatchEvent(new KeyboardEvent(t,{code,key:code.slice(-1).toLowerCase(),bubbles:true}));
window.tour={
  start(){post('/__mark?scene',String(Date.now()))},
  // "Q W E:2" presses those keys in turn; :2 holds for two counts; Q+E presses together
  play(tune,ms=380){(async()=>{for(const n of tune.split(' ')){const [k,c=1]=n.split(':'),ks=k.split('+').map(x=>'Key'+x);
    ks.forEach(x=>key('keydown',x));await wait(ms*c-40);ks.forEach(x=>key('keyup',x));await wait(40)}})()},
  // a native menu would not show in the recording, so outline the list and change it
  pick(sel,text){const s=document.querySelector(sel),o=[...s.options].find(o=>o.value===text||o.textContent.includes(text));
    if(!o)throw Error('no '+text+' in '+sel);
    s.style.outline='4px solid #b3123f';setTimeout(()=>s.style.outline='',1400);
    s.value=o.value;s.dispatchEvent(new Event('input',{bubbles:true}));s.dispatchEvent(new Event('change',{bubbles:true}))},
  slide(sel,to,ms=900){const s=document.querySelector(sel),from=+s.value,t0=performance.now();
    const go=()=>{const x=Math.min(1,(performance.now()-t0)/ms);s.value=from+(to-from)*x;s.dispatchEvent(new Event('input',{bubbles:true}));
      if(x<1)setTimeout(go,40);else s.dispatchEvent(new Event('change',{bubbles:true}))};go()},
  async finish(){if(rec?.state!=='recording')throw Error('no sound was recorded');
    await new Promise(f=>{rec.onstop=f;rec.stop()});await sent}};
})()</script>"""


class Tour(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(ROOT), **k)

    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path.split("?")[0] not in ("/", "/index.html"):
            return super().do_GET()
        page = (ROOT / "index.html").read_text().replace("<head>", "<head>" + TAP, 1).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(page)))
        self.end_headers()
        self.wfile.write(page)

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        if self.path == "/__sound":
            with open(OUT / "sound.webm", "ab") as f:
                f.write(body)
        elif self.path.startswith("/__mark?"):
            marks = OUT / "marks.json"
            was = json.loads(marks.read_text()) if marks.exists() else {}
            was.setdefault(self.path.split("?")[1], int(body) / 1000)
            marks.write_text(json.dumps(was))
        self.send_response(204)
        self.end_headers()


if __name__ == "__main__":
    http.server.HTTPServer(("127.0.0.1", int(sys.argv[1])), Tour).serve_forever()
