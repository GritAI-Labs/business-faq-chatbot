#!/usr/bin/env python
"""Business FAQ Chatbot — a grounded customer-support assistant for any business.
Point it at a business.json and it answers customer questions using ONLY that info
(no hallucinating). Backend auto-selects: Anthropic Claude API if ANTHROPIC_API_KEY
is set, otherwise a local Ollama model.

  pip install flask requests anthropic
  python app.py            # http://127.0.0.1:8500

Project #1 of the "30 Projects in 15 Days" challenge — GritAI.
"""
import os, json, html
from flask import Flask, request, jsonify, Response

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
    chips = "".join(f"<button class='chip' onclick=\"ask(this.textContent)\">{html.escape(f['q'])}</button>"
                    for f in b.get("faq", [])[:4])
    return Response(PAGE.replace("{{NAME}}", html.escape(b["name"]))
                    .replace("{{TAG}}", html.escape(b.get("tagline", "")))
                    .replace("{{CHIPS}}", chips), mimetype="text/html")

@app.route("/api/chat", methods=["POST"])
def api_chat():
    msgs = request.get_json(force=True).get("messages", [])
    def gen():
        try:
            for chunk in chat_stream(msgs):
                yield "data: " + json.dumps({"t": chunk}) + "\n\n"
        except Exception as e:
            yield "data: " + json.dumps({"t": f"(assistant unavailable: {str(e)[:120]})"}) + "\n\n"
        yield "data: [DONE]\n\n"
    return Response(gen(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>{{NAME}} — Assistant</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><style>
:root{color-scheme:light dark}
*{box-sizing:border-box}body{margin:0;font-family:'Segoe UI',system-ui,sans-serif;background:#f4f1ea;color:#241f1b;display:flex;justify-content:center}
.app{width:100%;max-width:560px;height:100dvh;display:flex;flex-direction:column;background:#fffdf8}
header{padding:16px 20px;background:#3b2a1e;color:#fff}header h1{margin:0;font-size:19px}header p{margin:2px 0 0;font-size:13px;color:#d8c7b6}
#log{flex:1;overflow-y:auto;padding:16px;display:flex;flex-direction:column;gap:10px}
.msg{max-width:82%;padding:10px 13px;border-radius:14px;line-height:1.4;font-size:15px;white-space:pre-wrap}
.user{align-self:flex-end;background:#3b2a1e;color:#fff;border-bottom-right-radius:4px}
.bot{align-self:flex-start;background:#efe7db;color:#241f1b;border-bottom-left-radius:4px}
.chips{padding:0 16px 8px;display:flex;flex-wrap:wrap;gap:6px}
.chip{background:#efe7db;border:1px solid #d8c7b6;border-radius:16px;padding:6px 11px;font-size:12.5px;cursor:pointer;color:#3b2a1e}
.chip:hover{background:#e2d5c4}
form{display:flex;gap:8px;padding:12px 16px;border-top:1px solid #e6ddd0}
input{flex:1;padding:11px 14px;border:1px solid #d8c7b6;border-radius:22px;font-size:15px;background:#fff;color:#241f1b}
button.send{background:#3b2a1e;color:#fff;border:0;border-radius:22px;padding:0 18px;cursor:pointer;font-size:15px}
.foot{text-align:center;font-size:11px;color:#a08c78;padding:6px}
.typing{display:inline-flex;gap:4px;align-items:center}
.typing span{width:7px;height:7px;border-radius:50%;background:#a58c74;animation:bd 1.2s infinite ease-in-out}
.typing span:nth-child(2){animation-delay:.2s}.typing span:nth-child(3){animation-delay:.4s}
@keyframes bd{0%,60%,100%{transform:translateY(0);opacity:.4}30%{transform:translateY(-5px);opacity:1}}
button.send:disabled{opacity:.5;cursor:default}
</style></head><body><div class="app">
<header><h1>{{NAME}}</h1><p>{{TAG}} · ask me anything</p></header>
<div id="log"><div class="msg bot">Hi! I'm the {{NAME}} assistant. Ask about hours, services, or orders.</div></div>
<div class="chips">{{CHIPS}}</div>
<form onsubmit="send();return false;"><input id="in" placeholder="Type your question…" autocomplete="off"><button class="send" id="btn">Send</button></form>
<div class="foot">AI assistant · answers from this business's info only</div>
</div><script>
const log=document.getElementById('log'),inp=document.getElementById('in'),btn=document.getElementById('btn');let hist=[],busy=false;
function add(t,who){const d=document.createElement('div');d.className='msg '+who;d.textContent=t;log.appendChild(d);log.scrollTop=log.scrollHeight;return d;}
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
