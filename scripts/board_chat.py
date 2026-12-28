"""scripts/board_chat.py: a chat page for the desk's message board. See the open questions, read every
conversation, answer as the human. Plain code, standard library only.

    .venv/bin/python scripts/board_chat.py              # http://127.0.0.1:8766
    .venv/bin/python scripts/board_chat.py --port 8800

From a Mac: ssh -N -L 8766:localhost:8766 greg@<this machine>, then open http://localhost:8766

It listens on 127.0.0.1 unless --host says otherwise. On the network (--host 0.0.0.0) every request from another
machine needs the access key in ~/.config/opus-desk/board-chat.key (made on first use, mode 600): open
http://<this machine>:8766/?key=<key> once and a cookie (HttpOnly, SameSite=Strict, one year) keeps it. A request from
this machine (or through an SSH tunnel) with a localhost Host header needs no key. Writes go through board.post() (the same lock and checks as `board.py post`), always
from the human (DESK_HUMAN, default greg), never as an agent or the desk. A POST must carry this run's random token,
which only the page served by this run knows, and a localhost Host header, so another web page open in your browser
can't post for you. Agent text is shown with textContent, never as HTML. Times are shown in Pacific time; the board
keeps UTC.
"""
import argparse, datetime as dt, glob, json, os, secrets, subprocess, sys
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import board  # noqa: E402

KEY_FILE = os.path.expanduser("~/.config/opus-desk/board-chat.key")
COOKIE = "board_key"
MAX_POST = 16_000   # request bytes; board.post() itself cuts the body at board.MAX_BODY


def names(root=ROOT, msgs=None):
    """Who the human may write to: the agents and teams on the desk, everyone who has posted, and 'all'."""
    out = {os.path.basename(p)[:-3] for p in glob.glob(os.path.join(root, "agents", "*.md"))} - {"CHANGELOG"}
    out |= {os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(root, "ensembles", "*", "brief.md"))}
    out |= {"monitor", "scout", "all"}
    for m in msgs if msgs is not None else board.read_all(root):
        out.add(m["from"])
        out.update(m["to"])
    return sorted(out - {board.HUMAN})


def desk(root=ROOT):
    """The desk manager's pause file, the resource hold and the jobs still running (reports/manager_state.json)."""
    pause, hold = os.path.join(root, "logs", "MANAGER_PAUSE"), os.path.join(root, "logs", "RESOURCE_HOLD")
    try:
        with open(os.path.join(root, "reports", "manager_state.json")) as f:
            running = [{"action": r.get("action"), "name": r.get("name"), "since": r.get("since")}
                       for r in json.load(f).get("running") or []]
    except (OSError, ValueError, AttributeError):
        running = []
    since = None
    if os.path.exists(pause):
        since = dt.datetime.fromtimestamp(os.path.getmtime(pause), dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"paused": since is not None, "paused_at": since, "hold": os.path.exists(hold), "running": running}


def set_pause(on, root=ROOT):
    """Pause: write logs/MANAGER_PAUSE (the manager starts nothing new; running jobs finish). Resume: remove it (the
    manager's watch wakes it at once). The same file `touch logs/MANAGER_PAUSE` makes."""
    pause = os.path.join(root, "logs", "MANAGER_PAUSE")
    if on:
        os.makedirs(os.path.dirname(pause), exist_ok=True)
        if not os.path.exists(pause):
            with open(pause, "w") as f:
                f.write(f"paused from the board chat by {board.HUMAN} at "
                        f"{dt.datetime.now(dt.timezone.utc):%Y-%m-%dT%H:%M:%SZ}\n")
    else:
        try:
            os.remove(pause)
        except FileNotFoundError:
            pass
    return desk(root)


def state(root=ROOT, after=0):
    msgs = board.read_all(root)
    return {"human": board.HUMAN, "desk": board.DESK, "topics": list(board.AGENT_TOPICS), "names": names(root, msgs),
            "open": [m["id"] for m in board.open_questions(root, msgs=msgs)],
            "messages": [m for m in msgs if m["id"] > after], "last": max((m["id"] for m in msgs), default=0)}


def send(data, root=ROOT):
    """Post one message from the human. data: {to: [..], topic, body, re}. Returns the message; ValueError if bad."""
    to = data.get("to") or []
    to = [to] if isinstance(to, str) else to
    known = set(names(root))
    bad = [t for t in to if t not in known]
    if bad:
        raise ValueError(f"unknown recipient: {', '.join(map(str, bad))}")
    if (data.get("topic") or "note") not in board.AGENT_TOPICS:
        raise ValueError(f"topic must be one of {', '.join(board.AGENT_TOPICS)} (results come from the desk's code)")
    re_ = data.get("re")
    if re_ not in (None, ""):
        try:
            re_ = int(re_)
        except (TypeError, ValueError):
            raise ValueError("re must be a message id")
    else:
        re_ = None
    return board.post(board.HUMAN, to, data.get("topic") or "note", data.get("body") or "", re=re_, root=root)


def access_key(path=KEY_FILE):
    """The network access key: read, or made once (mode 600)."""
    try:
        with open(path) as f:
            k = f.read().strip()
        if k:
            return k
    except FileNotFoundError:
        pass
    os.makedirs(os.path.dirname(path), exist_ok=True)
    k = secrets.token_urlsafe(18)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(k + "\n")
    return k


def refresh_status(root=ROOT):
    """Rebuild the status page now (in the background), so its Pause/Resume button and Needs attention show the change."""
    try:
        subprocess.Popen([sys.executable, os.path.join(root, "scripts", "status_page.py"), "--running"], cwd=root,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        pass


def make_handler(token, port, root=ROOT, key=None, refresh=None):
    """key: None = localhost only; else requests from other machines need it (cookie, or ?key= once).
    refresh: called after a pause or resume (default: rebuild the status page)."""
    refresh = refresh or (lambda: refresh_status(root))
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}", "127.0.0.1", "localhost"}

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _out(self, code, body, ctype="application/json", extra=(), framed=False):
            b = body.encode() if isinstance(body, str) else body
            self.send_response(code)
            for k, v in extra:
                self.send_header(k, v)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy",
                             "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
                             "connect-src 'self'" + ("" if framed else "; frame-ancestors 'none'"))
            self.end_headers()
            self.wfile.write(b)

        def _host_ok(self):
            """Local (no key needed): from this machine with a localhost Host header, so a page from another site
            can't pose as localhost. Otherwise the access key's cookie: a site that rebinds its name to this machine
            never gets the cookie, which belongs to this machine's address."""
            if self.client_address[0] in ("127.0.0.1", "::1") and self.headers.get("Host", "") in hosts:
                return True
            if key is None:
                return False
            if secrets.compare_digest(self.headers.get("X-Board-Key", ""), key):   # the embedded page (no cookies there)
                return True
            c = SimpleCookie()
            try:
                c.load(self.headers.get("Cookie", ""))
            except Exception:
                return False
            return COOKIE in c and secrets.compare_digest(c[COOKIE].value, key)

        def _login(self, u):
            """GET /?key=K with the right key: set the cookie and go to the page without the key in the address."""
            q = parse_qs(u.query)
            got = q.get("key", [""])[0]
            if key is None or not got or not secrets.compare_digest(got, key):
                return False
            if q.get("embed"):   # inside the status page's Chat tab: a cross-site frame gets no cookies, so the page
                self._out(200, page(token, key), "text/html", framed=True)   # sends the key itself on each call
                return True
            self.send_response(303)
            self.send_header("Location", "/")
            self.send_header("Set-Cookie", f"{COOKIE}={key}; Path=/; Max-Age=31536000; HttpOnly; SameSite=Strict")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return True

        def do_GET(self):
            u = urlparse(self.path)
            if u.path == "/" and self._login(u):
                return
            if not self._host_ok():
                if key is not None and u.path == "/":
                    return self._out(401, "<p>Board chat: open this page once as /?key=&lt;key&gt;. The key is in "
                                          "~/.config/opus-desk/board-chat.key on the desk machine.</p>", "text/html")
                return self._out(403, '{"error": "forbidden"}')
            if u.path == "/":
                return self._out(200, page(token), "text/html")
            if u.path == "/api/state":
                try:
                    after = int(parse_qs(u.query).get("after", ["0"])[0])
                except ValueError:
                    after = 0
                return self._out(200, json.dumps(state(root, after), ensure_ascii=False))
            return self._out(404, '{"error": "not found"}')

        def _desk(self):
            """POST /api/desk from the status page's Pause/Resume button: a plain form (key, pause=1|0), so the
            browser sends it from any page without a preflight; the access key in the body is the permission (the
            status page carries it, agents never see that page). Answers with the desk's state, readable by any page."""
            cors = (("Access-Control-Allow-Origin", "*"),)
            n = int(self.headers.get("Content-Length") or 0)
            if n > MAX_POST:
                return self._out(413, '{"error": "too large"}', extra=cors)
            form = parse_qs(self.rfile.read(n).decode("utf-8", "replace"))
            got = form.get("key", [""])[0]
            local = self.client_address[0] in ("127.0.0.1", "::1") and self.headers.get("Host", "") in hosts
            if not local and (key is None or not got or not secrets.compare_digest(got, key)):
                return self._out(403, '{"error": "forbidden: wrong or missing access key"}', extra=cors)
            want = form.get("pause", [""])[0]
            if want not in ("0", "1"):
                return self._out(400, '{"error": "pause must be 1 or 0"}', extra=cors)
            st = set_pause(want == "1", root)
            refresh()
            return self._out(200, json.dumps(st), extra=cors)

        def do_POST(self):
            if urlparse(self.path).path == "/api/desk":
                return self._desk()
            if not self._host_ok() or not secrets.compare_digest(self.headers.get("X-Board-Token", ""), token):
                return self._out(403, '{"error": "forbidden"}')
            route = urlparse(self.path).path
            if route != "/api/post":
                return self._out(404, '{"error": "not found"}')
            n = int(self.headers.get("Content-Length") or 0)
            if n > MAX_POST:
                return self._out(413, '{"error": "too large"}')
            try:
                m = send(json.loads(self.rfile.read(n) or b"{}"), root)
            except (ValueError, json.JSONDecodeError) as e:
                return self._out(400, json.dumps({"error": str(e)}))
            return self._out(200, json.dumps(m, ensure_ascii=False))

    return H


def page(token, key=""):
    return PAGE.replace("__TOKEN__", token).replace("__KEY__", key)


PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Desk board</title>
<style>
:root{--bg:#f6f6f4;--panel:#fff;--ink:#1d1d1b;--muted:#6b6b66;--line:#e2e1dc;--me:#e3edf9;--q:#b4571f;--qbg:#fbeee5;--desk:#f0f0ec;--accent:#2f62a8}
@media (prefers-color-scheme:dark){:root{--bg:#18181a;--panel:#212124;--ink:#ececea;--muted:#9a9a95;--line:#34343a;--me:#22344d;--q:#f0a070;--qbg:#3a2a20;--desk:#28282c;--accent:#7aa7e8}}
*{box-sizing:border-box}body{margin:0;font:14px/1.45 system-ui,-apple-system,Segoe UI,sans-serif;background:var(--bg);color:var(--ink);height:100vh;display:flex}
nav{width:250px;border-right:1px solid var(--line);background:var(--panel);overflow:auto;flex:none;padding:10px 0}
nav h1{font-size:15px;margin:4px 16px 10px}nav .sec{font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin:14px 16px 4px}
nav button{display:flex;justify-content:space-between;width:100%;border:0;background:none;color:inherit;font:inherit;text-align:left;padding:6px 16px;cursor:pointer}
nav button:hover{background:var(--desk)}nav button.on{background:var(--me);font-weight:600}
.badge{border-radius:9px;padding:0 7px;font-size:12px;background:var(--desk);color:var(--muted)}.badge.q{background:var(--qbg);color:var(--q);font-weight:600}
nav label{display:block;padding:6px 16px;color:var(--muted);font-size:13px}
main{flex:1;display:flex;flex-direction:column;min-width:0}
header{padding:10px 18px;border-bottom:1px solid var(--line);background:var(--panel);display:flex;gap:12px;align-items:baseline}
header b{font-size:15px}header span{color:var(--muted);font-size:13px}
#log{flex:1;overflow:auto;padding:14px 18px}
.msg{max-width:860px;margin:0 0 10px;padding:9px 12px;border-radius:10px;background:var(--panel);border:1px solid var(--line)}
.msg.me{margin-left:auto;background:var(--me);border-color:transparent}.msg.desk{background:var(--desk)}
.msg.open{border:2px solid var(--q)}
.meta{font-size:12px;color:var(--muted);display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:3px}
.meta .who{color:var(--ink);font-weight:600}.topic{border-radius:4px;padding:0 6px;background:var(--desk)}.topic.question{background:var(--qbg);color:var(--q);font-weight:600}
.body{white-space:pre-wrap;overflow-wrap:anywhere}.refs{font-size:12px;color:var(--muted);margin-top:4px}
.acts{margin-top:5px;display:flex;gap:10px}.acts a{font-size:12px;color:var(--accent);cursor:pointer}
form{border-top:1px solid var(--line);background:var(--panel);padding:10px 18px;display:flex;flex-direction:column;gap:6px}
.row{display:flex;gap:8px;align-items:center;flex-wrap:wrap;font-size:13px}
input,select,textarea{font:inherit;color:inherit;background:var(--bg);border:1px solid var(--line);border-radius:6px;padding:5px 8px}
textarea{width:100%;min-height:64px;resize:vertical}#to{min-width:220px}
#send{background:var(--accent);color:#fff;border:0;border-radius:6px;padding:6px 16px;font:inherit;font-weight:600;cursor:pointer}
#re-chip{display:none;background:var(--qbg);color:var(--q);border-radius:6px;padding:2px 8px}#re-chip a{cursor:pointer;margin-left:6px}
#err{color:var(--q)}.empty{color:var(--muted);padding:30px 0;text-align:center}
</style></head><body>
<nav><h1>Desk board</h1>
<button data-v="open">Open questions <span class="badge q" id="n-open">0</span></button>
<button data-v="me">To and from me</button>
<button data-v="all">Everything</button>
<label><input type="checkbox" id="holds"> show resource holds</label>
<div class="sec">Conversations</div><div id="convs"></div></nav>
<main><header><b id="title">Open questions</b><span id="sub"></span><span style="margin-left:auto" id="clock"></span></header>
<div id="log"></div>
<form id="f" autocomplete="off">
<div class="row">To <input id="to" list="names" placeholder="premarket_movers, all"> <datalist id="names"></datalist>
Topic <select id="topic"></select><span id="re-chip">reply to <span id="re-id"></span><a id="re-x" title="not a reply">✕</a></span>
<span id="err"></span><span style="margin-left:auto;color:var(--muted)">Ctrl+Enter sends</span></div>
<textarea id="body" placeholder="Write as the human. Agents read your messages in full at their next turn."></textarea>
<div class="row"><button id="send" type="submit">Send</button></div></form></main>
<script>
const TOKEN="__TOKEN__",KEY="__KEY__",KH=KEY?{"X-Board-Key":KEY}:{};let S={messages:[],open:[],names:[],topics:[],human:"greg",desk:"desk"},last=0,view="open",reTo=null;
const $=id=>document.getElementById(id);
const PT=new Intl.DateTimeFormat("en-US",{timeZone:"America/Los_Angeles",month:"short",day:"numeric",hour:"numeric",minute:"2-digit"});
const pt=s=>PT.format(new Date(s))+" PT";
const isHold=m=>m.from===S.desk&&(/^BLOCKER |^RESOURCE HOLD|^Resource hold cleared/.test(m.body));
const party=m=>m.from===S.human||m.from===S.desk?m.to.filter(t=>t!==S.human):[m.from];
function el(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!=null)e.textContent=text;return e}
async function load(){
  try{const r=await fetch("/api/state?after="+last,{headers:KH});const d=await r.json();
    const first=!last;S.open=d.open;S.names=d.names;S.topics=d.topics;S.human=d.human;S.desk=d.desk;
    if(d.messages.length){S.messages.push(...d.messages);last=d.last}
    if(first)setup();if(first||d.messages.length)render();else counts();$("clock").textContent="updated "+PT.format(new Date());
  }catch(e){$("clock").textContent="can't reach the board server"}
}
function setup(){
  $("topic").replaceChildren(...S.topics.map(t=>{const o=el("option",null,t);o.value=t;if(t==="note")o.selected=true;return o}));
  $("names").replaceChildren(...S.names.map(n=>{const o=el("option");o.value=n;return o}));
  if(view.startsWith("c:"))$("to").value=view.slice(2);
}
function counts(){$("n-open").textContent=S.open.length}
function shown(){
  const holds=$("holds").checked,open=new Set(S.open);
  let ms=S.messages.filter(m=>holds||!isHold(m));
  if(view==="open")return ms.filter(m=>open.has(m.id));
  if(view==="me")return ms.filter(m=>m.from===S.human||m.to.includes(S.human));
  if(view==="all")return ms;
  if(view.startsWith("t:")){const ids=new Set([+view.slice(2)]);let top=+view.slice(2),by=new Map(S.messages.map(m=>[m.id,m]));
    while(by.get(top)&&by.has(by.get(top).re))top=by.get(top).re;ids.add(top);for(const m of S.messages)if(ids.has(m.re))ids.add(m.id);
    return S.messages.filter(m=>ids.has(m.id))}
  const n=view.slice(2);return ms.filter(m=>m.from===n||m.to.includes(n))
}
function render(){
  counts();
  const c=new Map();for(const m of S.messages){if(isHold(m))continue;for(const p of party(m))if(p!=="all")c.set(p,Math.max(c.get(p)||0,m.id))}
  const oq=new Map();for(const m of S.messages)if(S.open.includes(m.id))oq.set(m.from,(oq.get(m.from)||0)+1);
  $("convs").replaceChildren(...[...c.entries()].sort((a,b)=>b[1]-a[1]).map(([n])=>{
    const b=el("button",view==="c:"+n?"on":"");b.append(el("span",null,n));if(oq.get(n))b.append(el("span","badge q",oq.get(n)));
    b.onclick=()=>go("c:"+n);return b}));
  document.querySelectorAll("nav > button").forEach(b=>b.classList.toggle("on",b.dataset.v===view));
  const ms=shown(),log=$("log"),stick=log.scrollTop+log.clientHeight>=log.scrollHeight-40;
  $("title").textContent=view==="open"?"Open questions":view==="me"?"To and from me":view==="all"?"Everything":view.startsWith("t:")?"Thread #"+view.slice(2):view.slice(2);
  $("sub").textContent=ms.length+" message"+(ms.length===1?"":"s")+(view==="open"?" waiting for your answer":"");
  const open=new Set(S.open);
  log.replaceChildren(...(ms.length?ms.slice(-400).map(m=>{
    const d=el("div","msg"+(m.from===S.human?" me":m.from===S.desk?" desk":"")+(open.has(m.id)?" open":""));
    const meta=el("div","meta");meta.append(el("span","who",m.from===S.desk?"desk (fact)":m.from),el("span",null,"→ "+m.to.join(", ")),
      el("span","topic "+m.topic,m.topic),el("span",null,"#"+m.id+" · "+pt(m.at)));
    if(m.re){const a=el("a",null,"re #"+m.re);a.style.cursor="pointer";a.onclick=()=>go("t:"+m.id);meta.append(a)}
    d.append(meta,el("div","body",m.body));
    if(m.refs&&m.refs.length)d.append(el("div","refs","refs: "+m.refs.join(", ")));
    const acts=el("div","acts");
    if(m.from!==S.human){const r=el("a",null,open.has(m.id)?"Answer":"Reply");r.onclick=()=>reply(m);acts.append(r)}
    const t=el("a",null,"Thread");t.onclick=()=>go("t:"+m.id);acts.append(t);d.append(acts);return d})
    :[el("div","empty",view==="open"?"No open questions. Nothing is waiting for you.":"No messages here.")]));
  if(stick||view!==render.v)log.scrollTop=log.scrollHeight;render.v=view;
}
function go(v){view=v;history.replaceState(null,"","#"+encodeURIComponent(v));render();if(v.startsWith("c:")&&!reTo)$("to").value=v.slice(2)}
function reply(m){reTo=m.id;$("re-id").textContent="#"+m.id+" from "+m.from;$("re-chip").style.display="inline";
  $("to").value=m.from;$("topic").value="note";$("body").focus()}
$("re-x").onclick=()=>{reTo=null;$("re-chip").style.display="none"};
document.querySelectorAll("nav > button").forEach(b=>b.onclick=()=>go(b.dataset.v));
$("holds").onchange=render;
$("body").addEventListener("keydown",e=>{if(e.key==="Enter"&&(e.ctrlKey||e.metaKey)){e.preventDefault();$("f").requestSubmit()}});
$("f").onsubmit=async e=>{e.preventDefault();$("err").textContent="";
  const to=$("to").value.split(",").map(s=>s.trim()).filter(Boolean),body=$("body").value.trim();
  if(!to.length||!body){$("err").textContent="To and a message are needed";return}
  $("send").disabled=true;
  try{const r=await fetch("/api/post",{method:"POST",headers:{"Content-Type":"application/json","X-Board-Token":TOKEN,...KH},
      body:JSON.stringify({to,topic:$("topic").value,body,re:reTo})});const d=await r.json();
    if(!r.ok)throw new Error(d.error||r.status);
    $("body").value="";$("re-x").onclick();await load();
  }catch(err){$("err").textContent="Not sent: "+err.message}finally{$("send").disabled=false}
};
if(location.hash.length>1)view=decodeURIComponent(location.hash.slice(1));
load();setInterval(load,5000);
</script></body></html>
"""


def main(argv=None):
    ap = argparse.ArgumentParser(description="Chat page for the desk's message board")
    ap.add_argument("--port", type=int, default=8766)
    ap.add_argument("--host", default="127.0.0.1", help="0.0.0.0 = the local network too (then the access key is needed)")
    a = ap.parse_args(argv)
    token = secrets.token_urlsafe(24)
    lan = a.host not in ("127.0.0.1", "localhost", "::1")
    srv = ThreadingHTTPServer((a.host, a.port), make_handler(token, a.port, key=access_key() if lan else None))
    print(f"board chat on http://{a.host}:{a.port}  (posting as {board.HUMAN}"
          f"{'; other machines need the key in ' + KEY_FILE if lan else ''}; Ctrl+C stops it)", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
