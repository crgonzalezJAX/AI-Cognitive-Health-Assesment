"""
Millenia animated intro (shown once per visit, before the app).

Scene 1: the blue brain from the deck glows as a Start button.
Scene 2: the three real data sources (a typed clinical note on the left
monitor, the patient spreadsheet on the right monitor, and a pile of the
handwritten notes) stream into the Millenia brain.

Everything is HTML/CSS (no video files). The Start / Skip intro buttons
that enter the app are regular Streamlit buttons under the animation.
"""

import base64
import html
import io
from pathlib import Path

import pandas as pd
from PIL import Image

DEMO_DIR = Path(__file__).resolve().parent
ROOT_DIR = DEMO_DIR.parent


def _thumb_b64(path, width=300):
    try:
        from demo_ui import redacted_note_image
        im = redacted_note_image(path, path.stem.split("_")[-1])
    except Exception:
        im = Image.open(path).convert("RGB")
    im = im.resize((width, int(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=72)
    return base64.b64encode(buf.getvalue()).decode()


def _pile_html():
    picks = [("p0021", -9, -30, 10), ("p0012", 7, 26, 14), ("p0007", -3, -8, -2), ("p0003", 4, 12, -14)]
    parts = []
    for i, (pid, rot, dx, dy) in enumerate(picks):
        path = ROOT_DIR / "handwritten_clinical_notes" / f"handwritten_{pid}.jpg"
        if not path.is_file():
            continue
        parts.append(
            f'<img class="paper" style="--r:{rot}deg;--dx:{dx}px;--dy:{dy}px;--d:{1.5 + i * 0.22:.2f}s" '
            f'src="data:image/jpeg;base64,{_thumb_b64(path)}" alt="Handwritten clinical note">'
        )
    return "".join(parts)


def _note_text():
    path = ROOT_DIR / "clinical_notes" / "sample_unstructured_p0003.txt"
    if not path.is_file():
        return {"head": "<b>Clinical note</b>", "body": ""}
    raw = path.read_text(encoding="utf-8").strip().split("\n\n")
    title = raw[0].strip()
    body = " ".join(line.strip() for block in raw[1:] for line in block.splitlines())
    # head goes in as HTML (escaped); body is typed with textContent (safe as-is)
    return {"head": f"<b>Patient {html.escape(title)} · Progress note</b>", "body": body}


def _table_html():
    cols = ["Patient_ID", "Age", "MMSE_Score", "GDS_Score", "Sleep_Quality", "Physical_Activity", "BMI"]
    heads = ["ID", "Age", "MMSE", "GDS", "Sleep", "Activity", "BMI"]
    try:
        df = pd.read_excel(ROOT_DIR / "cognitive_health_multidomain_50_10-7-26.xlsx").head(11)
        rows = "".join(
            "<tr>" + "".join(f"<td>{html.escape(str(r[c]))}</td>" for c in cols) + "</tr>"
            for _, r in df.iterrows()
        )
    except Exception:
        rows = ""
    letters = "".join(f"<th class='col'>{l}</th>" for l in "ABCDEFG")
    head = "".join(f"<th>{h}</th>" for h in heads)
    return f"<table><tr><th class='corner'></th>{letters}</tr><tr><th class='rn'>1</th>{head}</tr>" + \
        rows.replace("<tr>", "<tr><th class='rn'>·</th>") + "</table>"


INTRO_HTML = r"""
<!DOCTYPE html>
<html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;700&display=swap" rel="stylesheet">
<style>
  *{box-sizing:border-box;margin:0;padding:0}
  html,body{height:100%;background:transparent;overflow:hidden;
    font-family:'Century Gothic',CenturyGothic,'Poppins','Segoe UI',sans-serif}
  .stage{position:relative;width:100%;height:100%;border-radius:18px;overflow:hidden;
    background:radial-gradient(120% 95% at 50% 30%,#3a2766 0%,#2A1F49 55%,#160f2c 100%)}
  .stars span{position:absolute;width:3px;height:3px;border-radius:50%;background:#bfe3ff;opacity:0;
    animation:tw 4s ease-in-out infinite}
  @keyframes tw{0%,100%{opacity:0}50%{opacity:.75}}
  .scene{position:absolute;inset:0;opacity:0;pointer-events:none;transition:opacity 1s ease}
  .scene.on{opacity:1;pointer-events:auto}

  /* ---------- Scene 1 ---------- */
  #s1{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:18px}
  .brand{color:#fff;font-weight:700;font-size:clamp(28px,5vw,54px);letter-spacing:.02em}
  .tagline{color:#F3C6E4;font-style:italic;font-size:clamp(13px,1.9vw,20px);margin-top:-10px}
  .brainbtn{position:relative;width:clamp(150px,24vw,250px);aspect-ratio:1;border-radius:50%;
    cursor:pointer;border:none;background:none;outline:none}
  .brainbtn img,.hub img{width:100%;height:100%;border-radius:50%;object-fit:cover;position:relative;z-index:2;
    box-shadow:0 0 30px 6px rgba(24,136,221,.55),0 0 90px 20px rgba(24,136,221,.25)}
  .brainbtn img{animation:pulse 2.6s ease-in-out infinite}
  @keyframes pulse{0%,100%{transform:scale(1)}50%{transform:scale(1.04)}}
  .ring{position:absolute;inset:-14px;border-radius:50%;border:2px solid rgba(159,212,255,.5);z-index:1;
    animation:ring 2.6s ease-out infinite}
  .ring.r2{animation-delay:1.3s}
  @keyframes ring{0%{transform:scale(.92);opacity:.9}100%{transform:scale(1.35);opacity:0}}
  .startlbl{color:#fff;font-weight:600;letter-spacing:.18em;font-size:clamp(12px,1.6vw,16px);
    background:rgba(179,17,102,.88);padding:8px 22px;border-radius:999px;
    box-shadow:0 4px 18px rgba(179,17,102,.45);cursor:pointer;user-select:none}
  .startlbl:hover{background:#c8197a}
  #s1.leave .brainbtn{animation:lift 1.1s cubic-bezier(.6,0,.4,1) forwards}
  #s1.leave .brand,#s1.leave .tagline,#s1.leave .startlbl{transition:opacity .35s;opacity:0}
  @keyframes lift{to{transform:translateY(-38%) scale(.75);opacity:0}}

  /* ---------- Scene 2 (designed on a 1600x900 canvas, scaled to fit) ---------- */
  .canvas{position:absolute;left:50%;top:50%;width:1600px;height:900px;transform-origin:0 0}
  .hub{position:absolute;left:705px;top:66px;width:190px;height:190px;border-radius:50%;
    opacity:0;transform:scale(.6)}
  #s2.on .hub{animation:hubin .9s ease forwards}
  @keyframes hubin{to{opacity:1;transform:scale(1)}}
  #s2.fed .hub img{animation:fed 1.6s ease-in-out infinite;
    box-shadow:0 0 40px 12px rgba(24,136,221,.75),0 0 140px 40px rgba(213,61,208,.35)}
  @keyframes fed{0%,100%{transform:scale(1)}50%{transform:scale(1.07)}}
  .hublabel{position:absolute;left:600px;top:16px;width:400px;text-align:center;color:#fff;
    font-weight:700;font-size:30px;letter-spacing:.03em;opacity:0}
  #s2.fed .hublabel{transition:opacity 1s .3s;opacity:1}

  .monitor{position:absolute;top:330px;width:500px;opacity:0}
  .monitor.left{left:90px;transform:translateX(-60px)}
  .monitor.right{left:1010px;transform:translateX(60px)}
  #s2.on .monitor.left{animation:slidein .9s .3s ease forwards}
  #s2.on .monitor.right{animation:slidein .9s .8s ease forwards}
  @keyframes slidein{to{opacity:1;transform:none}}
  .bezel{background:#14101f;border-radius:16px;padding:14px;box-shadow:0 14px 40px rgba(0,0,0,.45);
    border:2px solid #3b3158}
  .screen{height:270px;border-radius:6px;overflow:hidden;position:relative}
  .stand{width:90px;height:46px;margin:0 auto;background:linear-gradient(#2b2440,#1b1630)}
  .base{width:200px;height:12px;margin:0 auto;border-radius:8px;background:#2b2440}
  .doc{background:#fff;padding:14px 18px;font-size:13.5px;line-height:1.55;color:#2A1F49}
  .doc b{display:block;color:#B31166;margin-bottom:4px;font-size:14px}
  .doc .typed{display:inline}
  .caret{display:inline-block;width:7px;height:15px;background:#B31166;vertical-align:-2px;
    animation:blink .8s steps(1) infinite}
  @keyframes blink{50%{opacity:0}}
  .xl{background:#fff}
  .xlbar{height:26px;background:#217346;color:#fff;font-size:13px;font-weight:600;
    padding:4px 10px;letter-spacing:.02em}
  .xl table{border-collapse:collapse;width:100%;font-size:12.5px;color:#222}
  .xl th,.xl td{border:1px solid #d9d9d9;padding:2px 6px;text-align:center;white-space:nowrap}
  .xl th{background:#f3f3f3;color:#555;font-weight:600}
  .xl th.col{background:#e9e9e9;font-weight:500;color:#666}
  .xl th.corner,.xl th.rn{background:#e9e9e9;width:22px;color:#888;font-weight:500}
  .xl tr:nth-child(3) td{background:#e8f2ec}
  .xl tr td{opacity:0}
  #s2.on .xl tr td{animation:cell .3s ease forwards}
  @keyframes cell{to{opacity:1}}

  .pile{position:absolute;left:640px;top:430px;width:320px;height:300px}
  .paper{position:absolute;left:20px;top:20px;width:280px;border-radius:4px;
    box-shadow:0 8px 22px rgba(0,0,0,.45);opacity:0;
    transform:translate(var(--dx),calc(var(--dy) - 160px)) rotate(calc(var(--r) * 3))}
  #s2.on .paper{animation:drop .8s cubic-bezier(.3,1.3,.5,1) forwards;animation-delay:var(--d)}
  @keyframes drop{to{opacity:1;transform:translate(var(--dx),var(--dy)) rotate(var(--r))}}

  .lbl{position:absolute;color:#fff;font-size:22px;font-weight:600;text-align:center;opacity:0;
    display:flex;align-items:center;justify-content:center;gap:10px}
  .lbl small{display:block;color:#F3C6E4;font-size:15px;font-weight:400}
  #s2.on .lbl{animation:fade .8s 2.6s ease forwards}
  @keyframes fade{to{opacity:1}}

  .dot{position:absolute;left:0;top:0;width:11px;height:11px;border-radius:50%;opacity:0;
    background:#9fd4ff;box-shadow:0 0 12px 3px rgba(24,136,221,.9)}
  .dot.m{background:#f3a6ec;box-shadow:0 0 12px 3px rgba(213,61,208,.9)}
  #s2.flow .dot{animation:flow 2.4s linear infinite}
  @keyframes flow{0%{offset-distance:0%;opacity:0}12%{opacity:1}85%{opacity:1}100%{offset-distance:100%;opacity:0}}
  svg.trails{position:absolute;inset:0;width:1600px;height:900px;pointer-events:none}
  svg.trails path{fill:none;stroke:rgba(159,212,255,.18);stroke-width:2;stroke-dasharray:6 10;opacity:0}
  #s2.flow svg.trails path{transition:opacity 1s;opacity:1}

  .caption{position:absolute;left:50%;top:822px;transform:translate(-50%,12px);color:#fff;
    font-size:26px;padding:12px 28px;border-radius:999px;white-space:nowrap;
    background:rgba(42,31,73,.88);border:1px solid rgba(213,61,208,.5);opacity:0;transition:all .9s ease}
  .caption b{color:#F3C6E4}
  .caption.show{opacity:1;transform:translate(-50%,0)}
</style></head>
<body>
<div class="stage" id="stage">
  <div class="stars" id="stars"></div>

  <div class="scene on" id="s1">
    <div class="brand">Millenia</div>
    <div class="tagline">See the signals. Understand the story.</div>
    <button class="brainbtn" id="go" aria-label="Start the Millenia story">
      <span class="ring"></span><span class="ring r2"></span>
      <img src="data:image/png;base64,__BRAIN__" alt="Millenia brain">
    </button>
    <div class="startlbl" id="go2">▶&nbsp; START</div>
  </div>

  <div class="scene" id="s2">
    <div class="canvas" id="canvas">
      <svg class="trails" viewBox="0 0 1600 900">
        <path d="M340 335 C 360 170, 600 130, 705 175"/>
        <path d="M1260 335 C 1240 170, 1000 130, 895 175"/>
        <path d="M800 440 C 790 390, 810 320, 800 258"/>
      </svg>

      <div class="monitor left">
        <div class="bezel"><div class="screen doc" id="doc"></div></div>
        <div class="stand"></div><div class="base"></div>
      </div>
      <div class="monitor right">
        <div class="bezel"><div class="screen xl">
          <div class="xlbar">▦ cognitive_health_multidomain.xlsx</div>
          __TABLE__
        </div></div>
        <div class="stand"></div><div class="base"></div>
      </div>
      <div class="pile">__PILE__</div>

      <div class="lbl" style="left:90px;top:700px;width:500px">📄<div>Typed clinical notes<small>.txt</small></div></div>
      <div class="lbl" style="left:1010px;top:700px;width:500px">📊<div>Patient records<small>.xlsx</small></div></div>
      <div class="lbl" style="left:560px;top:735px;width:480px">✍️<div>Handwritten notes<small>.jpg · read with OCR</small></div></div>

      <div class="hub"><img src="data:image/png;base64,__BRAIN__" alt="Millenia brain"></div>
      <div class="hublabel">Millenia</div>
      <div id="dots"></div>
      <div class="caption" id="cap">Millenia brings every source together into <b>one explainable assessment</b>.</div>
    </div>
  </div>
</div>
<script>
  const st=document.getElementById('stars');
  for(let i=0;i<60;i++){const s=document.createElement('span');
    s.style.left=Math.random()*100+'%';s.style.top=Math.random()*100+'%';
    s.style.animationDelay=(Math.random()*4)+'s';st.appendChild(s);}

  // scale the 1600x900 canvas to the frame
  const cv=document.getElementById('canvas');
  function fit(){const W=innerWidth,H=innerHeight,k=Math.min(W/1600,H/900);
    cv.style.transform=`translate(${-800*k}px,${-450*k}px) scale(${k})`;}
  addEventListener('resize',fit); fit();

  // particles along the three paths
  const paths=["M340 335 C 360 170, 600 130, 705 175","M1260 335 C 1240 170, 1000 130, 895 175",
               "M800 440 C 790 390, 810 320, 800 258"];
  const dots=document.getElementById('dots');
  paths.forEach((p,pi)=>{for(let i=0;i<9;i++){const d=document.createElement('div');
    d.className='dot'+(i%3===1?' m':''); d.style.offsetPath=`path('${p}')`;
    d.style.animationDelay=(i*0.27+pi*0.09)+'s'; dots.appendChild(d);}});

  // stagger the spreadsheet cells
  document.querySelectorAll('.xl tr').forEach((tr,ri)=>tr.querySelectorAll('td')
    .forEach((td,ci)=>td.style.animationDelay=(1.2+ri*0.07+ci*0.02)+'s'));

  // type out the clinical note
  const NOTE=__NOTE__;
  function typeNote(){const el=document.getElementById('doc');
    const head=NOTE.head, body=NOTE.body;
    el.innerHTML=head+'<span class="typed"></span><span class="caret"></span>';
    const t=el.querySelector('.typed'); let i=0;
    const tick=setInterval(()=>{t.textContent=body.slice(0,i+=3); if(i>=body.length) clearInterval(tick);},28);}

  let started=false;
  function begin(){
    if(started) return; started=true;
    const s1=document.getElementById('s1'), s2=document.getElementById('s2');
    s1.classList.add('leave');
    setTimeout(()=>{s1.classList.remove('on'); s2.classList.add('on'); typeNote();},900);
    setTimeout(()=>s2.classList.add('flow'),4300);
    setTimeout(()=>s2.classList.add('fed'),6000);
    setTimeout(()=>document.getElementById('cap').classList.add('show'),6600);
  }
  document.getElementById('go').onclick=begin;
  document.getElementById('go2').onclick=begin;
</script>
</body></html>
"""


def intro_html(brain_b64):
    import json

    return (INTRO_HTML
            .replace("__BRAIN__", brain_b64)
            .replace("__TABLE__", _table_html())
            .replace("__PILE__", _pile_html())
            .replace("__NOTE__", json.dumps(_note_text())))
