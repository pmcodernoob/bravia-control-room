"""Exercise the public board against a disposable TV fixture and optionally save a screenshot.

    python3 tests/browser_smoke.py --screenshot docs/control-room.png

Set CHROME_BIN to a Chrome/Chromium executable if it is not on PATH.
"""
import argparse
import os
import shutil
import subprocess
import tempfile
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "web"
MOCK = """
const fixture={role:"mac",csrf:"fixture",apps:["YouTube","Netflix","Prime Video","JioHotstar","Sony LIV","Apple TV","YouTube Music"].map((label,i)=>({id:["youtube","netflix","prime","hotstar","sonyliv","appletv","youtubemusic"][i],label})),tv:{connected:true,host:"test-tv",port:5555},pointerAvailable:true,phone:{enabled:false},adbAvailable:true};
const calls=[];
const nativeFetch=window.fetch.bind(window);
window.fetch=async (url,options={})=>{
  if (!String(url).startsWith("/api/")) return nativeFetch(url,options);
  if (url==="/api/state") return new Response(JSON.stringify(fixture));
  if (options.headers?.["X-CSRF-Token"]!=="fixture") throw Error("Missing CSRF header");
  const data=JSON.parse(options.body);
  calls.push({url,data});
  if(url==="/api/phone") fixture.phone={enabled:data.enabled,url:"test-bridge.local",code:"123456",expiresIn:240};
  if(url==="/api/join") fixture.role="phone";
  if(url==="/api/connect") fixture.tv={...data,connected:true};
  return new Response(JSON.stringify({ok:true}));
};
"""
INTERACTIONS = """
window.addEventListener("load",async()=>{
  const wait=ms=>new Promise(r=>setTimeout(r,ms));
  const by=(...ids)=>ids.map(id=>document.getElementById(id)).find(Boolean);
  const assert=(condition,msg)=>{if(!condition) throw Error(msg);};
  const eventually=async(fn)=>{for(let i=0;i<30;i++){if(fn())return;await wait(45);}throw Error("Timed out waiting for "+fn);};
  try {
    const badge=by("badge","state-badge");
    await eventually(()=>badge.textContent==="TV connected");
    document.querySelector("[data-key=left]").click();
    document.querySelector(".app-netflix").click();
    await eventually(()=>calls.length===2);
    assert(calls[0].data.key==="left" && calls[1].data.id==="netflix","remote and app actions");
    by("phones","phones-open").click();
    by("enable","phone-enable").click();
    await eventually(()=>by("code","phone-code").textContent==="123456");
    by("phoneDialog","phones-dialog").close();
    fixture.role="guest";fixture.phonePairingAvailable=false;await refresh();
    const join=by("join","join-form");
    assert(join.hidden && by("guest-help").textContent.includes("Open Control Room.command"),"Mac session recovery");
    fixture.phonePairingAvailable=true;await refresh();
    assert(!join.hidden,"phone pairing form");
    join.elements.code.value="123456";join.requestSubmit();
    await eventually(()=>fixture.role==="phone");
    await eventually(()=>by("guest","join-area").hidden);
    assert(by("appearance").hidden && by("mouse","mode-mouse").hidden,"host-only controls");
    assert(document.documentElement.scrollWidth<=document.documentElement.clientWidth + 1,"mobile overflow");
    document.documentElement.dataset.testResult="pass";
  } catch(e) {document.documentElement.dataset.testResult="fail: "+e.message;}
});
"""


class FixtureHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        route = self.path.split("?", 1)[0]
        if route != "/":
            return super().do_GET()
        html = (WEB / "index.html").read_text()
        html = html.replace("<head>", "<head><script>" + MOCK + "</script>", 1)
        if "test" in self.path:
            html = html.replace("</body>", "<script>" + INTERACTIONS + "</script></body>", 1)
        page = html.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(page)))
        self.end_headers()
        self.wfile.write(page)

    def log_message(self, *args):
        pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--screenshot", type=Path)
    args = parser.parse_args()
    mac_chrome = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    chrome = os.environ.get("CHROME_BIN") or shutil.which("google-chrome") or shutil.which("chromium") or (str(mac_chrome) if mac_chrome.is_file() else None)
    if not chrome:
        parser.error("Set CHROME_BIN to the Chrome or Chromium executable.")
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(FixtureHandler, directory=str(WEB))) as server, tempfile.TemporaryDirectory() as profile:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = "http://127.0.0.1:" + str(server.server_port) + "/"
        flags = [chrome,"--headless","--disable-gpu","--disable-dev-shm-usage","--disable-background-networking","--disable-extensions","--disable-sync","--no-first-run","--hide-scrollbars","--user-data-dir="+profile]
        if os.name == "posix" and os.geteuid() == 0:
            # Isolated CI containers commonly run headless Chrome as root.
            flags.append("--no-sandbox")
        try:
            result = subprocess.run(flags+["--window-size=390,800","--virtual-time-budget=4500","--dump-dom",url+"?test"],capture_output=True,text=True,timeout=45,check=True)
            if 'data-test-result="pass"' not in result.stdout:
                raise RuntimeError("Browser checks failed. " + next((line[:400] for line in result.stdout.splitlines() if "data-test-result=" in line), "No completion marker."))
            print("Browser checks passed for D-pad, app launch, phone access, phone pairing and mobile layout.")
            if args.screenshot:
                args.screenshot.parent.mkdir(parents=True,exist_ok=True)
                subprocess.run(flags+["--window-size=1280,790","--virtual-time-budget=1500","--screenshot="+str(args.screenshot.resolve()),url],capture_output=True,timeout=45,check=True)
                if not args.screenshot.is_file() or args.screenshot.stat().st_size < 1000:
                    raise RuntimeError("Chrome did not save the screenshot.")
                print("Screenshot saved to", args.screenshot)
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
