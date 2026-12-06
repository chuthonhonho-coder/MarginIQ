"""MarginIQ design system: tokens + global CSS. Light, airy, one accent per meaning (green/red/yellow)."""
import streamlit as st

TOKENS = dict(green="#2E8B57", green_50="#EEF7F1", green_100="#D9EEE1", red="#C43D4B", red_50="#FBEEEF", red_100="#F4D5D9",
              yellow="#D69E2E", yellow_50="#FCF6E6", yellow_100="#F5E6BE", ink="#263238", muted="#6C7A83", faint="#9AA7AF",
              line="#E9EDEF", surface="#F8FAF9", white="#FFFFFF")

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Fraunces:opsz,wght@9..144,400;9..144,500&display=swap');
:root{--green:#2E8B57;--green-50:#EEF7F1;--green-100:#D9EEE1;--red:#C43D4B;--red-50:#FBEEEF;--red-100:#F4D5D9;
--yellow:#D69E2E;--yellow-50:#FCF6E6;--yellow-100:#F5E6BE;--ink:#263238;--muted:#6C7A83;--faint:#9AA7AF;--line:#E9EDEF;
--surface:#F8FAF9;--r:16px;--r-sm:10px;--ease:cubic-bezier(.22,.8,.3,1);}
html,body,[class*="css"],.stApp{font-family:'Inter',system-ui,sans-serif;color:var(--ink);background:#fff;}
#MainMenu,footer,[data-testid="stMainMenu"],[data-testid="stAppDeployButton"],[data-testid="stToolbarActions"],[data-testid="stDecoration"],[data-testid="stSidebar"],[data-testid="collapsedControl"]{display:none!important;}
header[data-testid="stHeader"]{background:rgba(255,255,255,.85);backdrop-filter:blur(8px);border-bottom:1px solid var(--line);}
[data-testid="stMainBlockContainer"]{max-width:1120px;padding:6rem 2rem 6rem;}
h1,h2,h3{font-family:'Fraunces',Georgia,serif!important;font-weight:400!important;letter-spacing:-.01em;color:var(--ink);}
p,li,label,span{font-size:.95rem;}
.mq-eyebrow{font-size:.72rem;letter-spacing:.14em;text-transform:uppercase;color:var(--muted);font-weight:600;margin-bottom:.5rem;}
.mq-title{font-family:'Fraunces',Georgia,serif;font-size:2.5rem;line-height:1.15;margin:0 0 .6rem;font-weight:400;color:var(--ink);letter-spacing:-.01em;}
.mq-sub{color:var(--muted);max-width:620px;line-height:1.6;margin-bottom:2rem;}
.mq-h2{font-family:'Fraunces',serif;font-size:1.35rem;margin:2.4rem 0 1rem;font-weight:400;}
.mq-muted{color:var(--muted);font-size:.85rem;}
/* reveal */
@keyframes rise{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes pop{from{opacity:0;transform:scale(.96)}to{opacity:1;transform:none}}
@keyframes shimmer{0%{background-position:-400px 0}100%{background-position:400px 0}}
.rv{opacity:0;animation:rise .7s var(--ease) forwards;animation-delay:calc(var(--i,0)*70ms);}
/* kpi */
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:1.5rem;border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:1.6rem 0;}
.kpi .l{font-size:.78rem;color:var(--muted);margin-bottom:.5rem;}
.kpi .v{font-family:'Fraunces',serif;font-size:2.1rem;line-height:1;letter-spacing:-.02em;}
.kpi .v small{font-family:Inter;font-size:.8rem;color:var(--muted);margin-left:.3rem;}
.kpi .n{font-size:.8rem;color:var(--muted);margin-top:.5rem;}
.pos{color:var(--green)}.neg{color:var(--red)}.warn{color:var(--yellow)}
/* chips + tooltip */
.chip{display:inline-flex;align-items:center;gap:.4rem;padding:.22rem .65rem;border-radius:99px;font-size:.72rem;font-weight:600;letter-spacing:.02em;position:relative;cursor:help;outline:none;transition:transform .2s var(--ease);}
.chip:hover,.chip:focus{transform:translateY(-1px);}
.chip i{width:6px;height:6px;border-radius:50%;background:currentColor;display:inline-block}
.chip.g{background:var(--green-50);color:var(--green)}.chip.r{background:var(--red-50);color:var(--red)}
.chip.y{background:var(--yellow-50);color:#A97A18}.chip.n{background:var(--surface);color:var(--muted)}
.tip{position:absolute;left:0;top:calc(100% + 8px);width:290px;background:#fff;color:var(--ink);border:1px solid var(--line);border-radius:12px;padding:.9rem 1rem;
box-shadow:0 12px 32px rgba(38,50,56,.10);opacity:0;visibility:hidden;transform:translateY(-4px);transition:all .2s var(--ease);z-index:50;font-weight:400;letter-spacing:0;text-transform:none;}
.chip:hover .tip,.chip:focus .tip{opacity:1;visibility:visible;transform:none;}
.tip b{display:block;font-size:.66rem;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);margin:.5rem 0 .1rem}.tip b:first-child{margin-top:0}
.tip span{font-size:.82rem;line-height:1.45;display:block}
/* stepper */
.steps{display:flex;gap:0;margin:0 0 2.2rem;overflow-x:auto;padding-bottom:.4rem;}
.step{flex:1;min-width:98px;position:relative;padding-top:1.5rem;font-size:.74rem;color:var(--faint);}
.step:before{content:"";position:absolute;left:0;right:0;top:.5rem;height:2px;background:var(--line);}
.step:after{content:"";position:absolute;left:0;top:.5rem;width:9px;height:9px;margin-top:-3.5px;border-radius:50%;background:#fff;border:2px solid var(--line);transition:all .4s var(--ease);}
.step.done{color:var(--ink)}.step.done:before{background:var(--green)}.step.done:after{background:var(--green);border-color:var(--green)}
.step.now{color:var(--ink);font-weight:600}.step.now:after{border-color:var(--green);box-shadow:0 0 0 5px var(--green-50)}
.step.lock{opacity:.7}
/* distribution + bars */
.dist{display:flex;height:12px;border-radius:99px;overflow:hidden;background:var(--surface);transform-origin:left;animation:grow .9s var(--ease) both;}
.dist div{height:100%}
.legend{display:flex;flex-wrap:wrap;gap:1.4rem;margin-top:.9rem;font-size:.82rem;color:var(--muted)}
.legend span:before{content:"";display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--c);margin-right:.45rem}
.legend b{color:var(--ink);font-weight:600;margin-left:.25rem}
.bars{display:grid;gap:.55rem}
.bar{display:grid;grid-template-columns:200px 1fr 120px;align-items:center;gap:1rem;font-size:.85rem;padding:.2rem 0;transition:background .2s;}
.bar:hover{background:var(--surface);border-radius:8px}
.bar .t{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.bar .a{text-align:right;font-variant-numeric:tabular-nums}
.track{position:relative;height:8px;background:var(--surface);border-radius:99px}
.fill{position:absolute;top:0;height:8px;border-radius:99px;transform-origin:left;animation:grow .8s var(--ease) both;animation-delay:calc(var(--i,0)*50ms + 200ms);}
.mid:before{content:"";position:absolute;left:50%;top:-3px;bottom:-3px;width:1px;background:var(--line)}
/* notes / finding */
.note{border-left:2px solid var(--yellow);background:var(--yellow-50);padding:.9rem 1.1rem;border-radius:0 var(--r-sm) var(--r-sm) 0;font-size:.88rem;line-height:1.55;margin:1rem 0}
.note.r{border-color:var(--red);background:var(--red-50)}.note.g{border-color:var(--green);background:var(--green-50)}
.find{border:1px solid var(--line);border-radius:var(--r);padding:1.4rem 1.5rem;margin-bottom:1rem;transition:box-shadow .25s var(--ease),transform .25s var(--ease);}
.find:hover{box-shadow:0 10px 30px rgba(38,50,56,.07);transform:translateY(-2px)}
.find .rid{font-size:.7rem;font-weight:600;letter-spacing:.1em;color:var(--muted)}
.find h4{font-family:'Fraunces',serif;font-weight:400;font-size:1.2rem;margin:.3rem 0 .9rem}
.find dl{display:grid;grid-template-columns:130px 1fr;gap:.55rem 1rem;margin:0;font-size:.86rem}
.find dt{color:var(--muted)}.find dd{margin:0;line-height:1.5}
.kv{display:flex;flex-wrap:wrap;gap:.4rem}.kv span{background:var(--surface);border-radius:8px;padding:.18rem .55rem;font-size:.78rem;font-variant-numeric:tabular-nums}
.sku-head{display:flex;align-items:center;gap:1rem;flex-wrap:wrap;margin-bottom:.4rem}
/* preloader */
.pre{position:fixed;inset:0;background:#fff;z-index:99999;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:1.2rem;
animation:preout .6s ease 1.5s forwards;pointer-events:none}
.pre .mark{display:flex;align-items:flex-end;gap:5px;height:44px}
.pre .mark i{width:9px;border-radius:3px;animation:bounce 1.1s var(--ease) infinite alternate}
.pre .mark i:nth-child(1){height:18px;background:var(--red);animation-delay:0s}.pre .mark i:nth-child(2){height:30px;background:var(--yellow);animation-delay:.12s}.pre .mark i:nth-child(3){height:44px;background:var(--green);animation-delay:.24s}
.pre .wm{font-family:'Fraunces',serif;font-size:1.5rem;letter-spacing:-.01em;animation:rise .8s var(--ease) both}
@keyframes bounce{from{transform:scaleY(.45)}to{transform:scaleY(1)}}
@keyframes preout{to{opacity:0;visibility:hidden}}
.brand{display:flex;align-items:center;gap:.6rem;font-family:'Fraunces',serif;font-size:1.25rem;margin-bottom:2rem}
.brand .mark{display:flex;align-items:flex-end;gap:2.5px;height:20px}.brand .mark i{width:5px;border-radius:2px}
/* skeleton */
.sk{height:14px;border-radius:8px;margin:.6rem 0;background:linear-gradient(90deg,var(--surface) 25%,#EEF2F0 37%,var(--surface) 63%);background-size:800px 100%;animation:shimmer 1.3s infinite linear}
/* native widgets */
.stButton>button{border-radius:99px;border:1px solid var(--line);background:#fff;color:var(--ink);padding:.55rem 1.4rem;font-weight:500;transition:all .25s var(--ease);}
.stButton>button:hover{border-color:var(--green);color:var(--green);transform:translateY(-1px);box-shadow:0 6px 18px rgba(46,139,87,.12)}
.stButton>button:focus-visible{outline:2px solid var(--green);outline-offset:2px}
.stButton>button[kind="primary"]{background:var(--green);border-color:var(--green);color:#fff}
.stButton>button[kind="primary"]:hover{background:#277A4B;color:#fff}
[data-baseweb="select"]>div,[data-baseweb="input"]>div,.stTextInput input{border-radius:var(--r-sm)!important;border-color:var(--line)!important}
[data-testid="stFileUploaderDropzone"]{border:1.5px dashed #CFD8DC;border-radius:var(--r);background:var(--surface);padding:2.2rem;transition:all .25s var(--ease)}
[data-testid="stFileUploaderDropzone"]:hover{border-color:var(--green);background:var(--green-50)}
[data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:var(--r);overflow:hidden}
[data-testid="stExpander"]{border:1px solid var(--line)!important;border-radius:var(--r)!important}
@media (prefers-reduced-motion:reduce){*{animation-duration:.01ms!important;animation-delay:0ms!important;transition-duration:.01ms!important}}
@media (max-width:720px){.bar{grid-template-columns:110px 1fr 90px}.find dl{grid-template-columns:1fr}.mq-title{font-size:1.9rem}}
"""


def inject():
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)
