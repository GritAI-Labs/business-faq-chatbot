#!/usr/bin/env python
"""Business FAQ Chatbot — a grounded customer-support assistant for any business.
Point it at a business.json and it answers customer questions using ONLY that info
(no hallucinating), streaming replies live. Backend auto-selects: Anthropic Claude API
if ANTHROPIC_API_KEY is set, otherwise a local Ollama model.

  pip install flask requests anthropic
  python app.py            # http://127.0.0.1:8500

Project #1 of the "30 Projects in 15 Days" challenge — GritAI.
"""
import os, json, html
from flask import Flask, request, Response

HERE = os.path.dirname(os.path.abspath(__file__))
BIZ = json.load(open(os.path.join(HERE, "business.json"), encoding="utf-8"))
PORT = int(os.environ.get("PORT", "8500"))

# ---- backend config (auto-select) --------------------------------------------
ANTHROPIC_KEY = os.environ.get("ANTHROPIC_API_KEY")
ANTHROPIC_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5")
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:7b")

def system_prompt():
    b = BIZ
    faq = "\n".join(f"Q: {f['q']}\nA: {f['a']}" for f in b.get("faq", []))
    hours = "\n".join(f"  {k}: {v}" for k, v in b.get("hours", {}).items())
    return (
        f"You are the customer-support assistant for {b['name']} ({b.get('tagline','')}).\n"
        f"Persona: {b.get('persona','Friendly and concise.')}\n\n"
        "Reply in plain, friendly text — no markdown, asterisks, bullet symbols, or headers. "
        "Answer customer questions using ONLY the business information below. "
        "If something isn't covered, say you're not sure and offer the phone number "
        f"({b.get('phone','')}) — do NOT make up facts, prices, or policies.\n\n"
        f"=== BUSINESS INFO ===\nName: {b['name']}\nAbout: {b.get('about','')}\n"
        f"Location: {b.get('location','')}\nPhone: {b.get('phone','')}\n"
        f"Hours:\n{hours}\nServices:\n- " + "\n- ".join(b.get("services", [])) +
        f"\nPolicies: {b.get('policies','')}\n\nFAQ:\n{faq}\n=== END ==="
    )

def chat_stream(messages):
    """Yield assistant text chunks as they generate. Auto-selects backend."""
    sys = system_prompt()
    msgs = [{"role": m["role"], "content": m["content"]} for m in messages]
    if ANTHROPIC_KEY:
        import anthropic
        client = anthropic.Anthropic(api_key=ANTHROPIC_KEY)
        with client.messages.stream(model=ANTHROPIC_MODEL, max_tokens=500, system=sys, messages=msgs) as s:
            for t in s.text_stream:
                yield t
        return
    # Ollama fallback (streaming)
    import requests
    with requests.post(f"{OLLAMA_URL}/api/chat", stream=True, timeout=90, json={
            "model": OLLAMA_MODEL, "stream": True,
            "messages": [{"role": "system", "content": sys}] + msgs,
            "options": {"temperature": 0.3}}) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if not line:
                continue
            d = json.loads(line)
            if d.get("message", {}).get("content"):
                yield d["message"]["content"]
            if d.get("done"):
                break

app = Flask(__name__)

@app.route("/")
def home():
    b = BIZ
    theme = b.get("theme", {})
    chips = "".join(f"<button class='chip' onclick=\"ask(this.textContent)\">{html.escape(f['q'])}</button>"
                    for f in b.get("faq", [])[:4])
    page = (PAGE.replace("{{NAME}}", html.escape(b["name"]))
                .replace("{{TAG}}", html.escape(b.get("tagline", "")))
                .replace("{{EMOJI}}", html.escape(b.get("emoji", "💬")))
                .replace("{{PRIMARY}}", theme.get("primary", "#3b2a1e"))
                .replace("{{ACCENT}}", theme.get("accent", "#c56b86"))
                .replace("{{CHIPS}}", chips))
    return Response(page, mimetype="text/html")

@app.route("/api/chat", methods=["POST"])
def api_chat():
    msgs = request.get_json(force=True).get("messages", [])
    def gen():
        try:
            for chunk in chat_stream(msgs):
                yield "data: " + json.dumps({"t": chunk}) + "\n\n"
        except Exception as e:
            import sys; print("chat error:", repr(e), file=sys.stderr, flush=True)
            phone = BIZ.get("phone", "")
            msg = ("Sorry — I'm having trouble answering right now. Please try again in a moment"
                   + (f", or call us at {phone}." if phone else "."))
            yield "data: " + json.dumps({"t": msg}) + "\n\n"
        yield "data: [DONE]\n\n"
    return Response(gen(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>{{NAME}} — Assistant</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
:root{--primary:{{PRIMARY}};--accent:{{ACCENT}};--ink:#2c2119;--cream:#faf5ee;--card:#ffffff;--muted:#9a897a;--line:#ece2d6}
*{box-sizing:border-box}
html,body{height:100%}
body{margin:0;font-family:'Segoe UI',system-ui,-apple-system,sans-serif;color:var(--ink);
 background:radial-gradient(130% 90% at 50% 0%,#fff 0%,var(--cream) 62%);display:flex;justify-content:center}
.app{width:100%;max-width:540px;height:100dvh;display:flex;flex-direction:column;background:var(--card);
 box-shadow:0 0 60px rgba(59,42,30,.10)}
header{position:relative;padding:16px 20px;color:#fff;display:flex;align-items:center;gap:13px;
 background:linear-gradient(135deg,var(--primary),#5a4234)}
.brand-av{width:44px;height:44px;border-radius:50%;display:grid;place-items:center;font-size:22px;flex:none;
 background:rgba(255,255,255,.16);box-shadow:0 2px 8px rgba(0,0,0,.15)}
.brand h1{margin:0;font-family:Georgia,'Times New Roman',serif;font-size:20px;font-weight:600;letter-spacing:.2px}
.brand .tag{margin:2px 0 0;font-size:12.5px;color:rgba(255,255,255,.80)}
.status{display:flex;align-items:center;gap:6px;font-size:11.5px;color:rgba(255,255,255,.72);margin-top:4px}
.dot{width:7px;height:7px;border-radius:50%;background:#57d38b;animation:pulse 2s infinite}
@keyframes pulse{0%{box-shadow:0 0 0 0 rgba(87,211,139,.5)}70%{box-shadow:0 0 0 6px rgba(87,211,139,0)}100%{box-shadow:0 0 0 0 rgba(87,211,139,0)}}
#log{flex:1;overflow-y:auto;padding:18px 16px;display:flex;flex-direction:column;gap:12px}
#log::-webkit-scrollbar{width:8px}#log::-webkit-scrollbar-thumb{background:#e0d4c4;border-radius:8px}
.row{display:flex;gap:9px;align-items:flex-end;animation:rise .28s ease both}
.row.user{flex-direction:row-reverse}
@keyframes rise{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
.av{width:30px;height:30px;border-radius:50%;flex:none;display:grid;place-items:center;font-size:15px;
 background:var(--cream);border:1px solid var(--line)}
.msg{max-width:78%;padding:11px 14px;border-radius:16px;line-height:1.45;font-size:14.5px;white-space:pre-wrap;
 box-shadow:0 1px 2px rgba(59,42,30,.06)}
.msg.bot{background:var(--cream);border:1px solid var(--line);color:var(--ink);border-bottom-left-radius:5px}
.msg.user{background:linear-gradient(135deg,var(--primary),#4a3527);color:#fff;border-bottom-right-radius:5px}
.chips{padding:2px 16px 10px;display:flex;flex-wrap:wrap;gap:7px}
.chip{background:#fff;border:1px solid var(--line);border-radius:18px;padding:7px 13px;font-size:12.5px;
 cursor:pointer;color:var(--primary);transition:.15s}
.chip:hover{border-color:var(--accent);color:var(--accent);transform:translateY(-1px);box-shadow:0 2px 6px rgba(0,0,0,.06)}
form{display:flex;gap:9px;padding:12px 14px;border-top:1px solid var(--line);background:var(--card)}
input{flex:1;padding:12px 16px;border:1px solid var(--line);border-radius:24px;font-size:15px;background:#fbf7f1;color:var(--ink);outline:none;transition:.15s}
input:focus{border-color:var(--accent);background:#fff;box-shadow:0 0 0 3px color-mix(in srgb,var(--accent) 18%,transparent)}
button.send{flex:none;width:46px;height:46px;border-radius:50%;border:0;cursor:pointer;display:grid;place-items:center;
 background:linear-gradient(135deg,var(--primary),#5a4234);color:#fff;transition:.15s}
button.send:hover{filter:brightness(1.12)}
button.send:disabled{opacity:.45;cursor:default}
button.send svg{width:19px;height:19px}
.foot{text-align:center;font-size:10.5px;color:var(--muted);padding:7px}
.foot b{color:#8a7867;font-weight:600}
.typing{display:inline-flex;gap:4px;align-items:center;padding:2px 0}
.typing span{width:7px;height:7px;border-radius:50%;background:var(--accent);opacity:.5;animation:bd 1.2s infinite ease-in-out}
.typing span:nth-child(2){animation-delay:.2s}.typing span:nth-child(3){animation-delay:.4s}
@keyframes bd{0%,60%,100%{transform:translateY(0);opacity:.35}30%{transform:translateY(-5px);opacity:1}}
</style></head>
<body><div class="app">
<header>
 <div class="brand-av">{{EMOJI}}</div>
 <div class="brand"><h1>{{NAME}}</h1><div class="tag">{{TAG}}</div>
  <div class="status"><span class="dot"></span> Online · replies instantly</div></div>
</header>
<div id="log"><div class="row bot"><div class="av">{{EMOJI}}</div>
 <div class="msg bot">Hi! I'm the {{NAME}} assistant. Ask me about hours, services, or orders.</div></div></div>
<div class="chips">{{CHIPS}}</div>
<form onsubmit="send();return false;">
 <input id="in" placeholder="Type your question…" autocomplete="off">
 <button class="send" id="btn" aria-label="Send">
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="22" y1="2" x2="11" y2="13"></line><polygon points="22 2 15 22 11 13 2 9 22 2"></polygon></svg>
 </button>
</form>
<div class="foot">AI assistant · answers only from this business's info · <b>GritAI</b></div>
</div><script>
const AV="{{EMOJI}}";
const log=document.getElementById('log'),inp=document.getElementById('in'),btn=document.getElementById('btn');let hist=[],busy=false;
function add(t,who){const row=document.createElement('div');row.className='row '+who;
 if(who==='bot'){const a=document.createElement('div');a.className='av';a.textContent=AV;row.appendChild(a);}
 const d=document.createElement('div');d.className='msg '+who;d.textContent=t;row.appendChild(d);
 log.appendChild(row);log.scrollTop=log.scrollHeight;return d;}
function ask(q){if(busy)return;inp.value=q;send();}
function setBusy(v){busy=v;btn.disabled=v;inp.disabled=v;}
async function send(){const q=inp.value.trim();if(!q||busy)return false;inp.value='';setBusy(true);
 add(q,'user');hist.push({role:'user',content:q});
 const b=add('','bot');b.innerHTML='<span class="typing"><span></span><span></span><span></span></span>';
 let reply='';
 try{
  const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({messages:hist})});
  const rd=r.body.getReader(),dec=new TextDecoder();let buf='';
  while(true){const {value,done}=await rd.read();if(done)break;buf+=dec.decode(value,{stream:true});
   let i;while((i=buf.indexOf('\\n\\n'))>=0){const line=buf.slice(0,i).trim();buf=buf.slice(i+2);
    if(!line.startsWith('data:'))continue;const p=line.slice(5).trim();if(p==='[DONE]')continue;
    try{const t=JSON.parse(p).t;reply+=t;b.textContent=reply;log.scrollTop=log.scrollHeight;}catch(e){}}}
  if(!reply){b.textContent='Sorry — no response.';}
  else hist.push({role:'assistant',content:reply});
 }catch(e){b.textContent='Sorry — something went wrong.';}
 setBusy(false);inp.focus();return false;}
</script></body></html>"""

if __name__ == "__main__":
    backend = "Claude API" if ANTHROPIC_KEY else f"Ollama ({OLLAMA_MODEL} @ {OLLAMA_URL})"
    print(f"Business FAQ Chatbot for '{BIZ['name']}' on http://127.0.0.1:{PORT}  [backend: {backend}]", flush=True)
    app.run(host="0.0.0.0", port=PORT, threaded=True)
