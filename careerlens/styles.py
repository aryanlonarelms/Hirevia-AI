"""Warm black / beige / crimson theme. Plotly chart blue mirrors screenshot."""
CSS = r"""
<style>
:root{--h-bg:#151313;--h-surface:#242021;--h-border:#3d3034;--h-crimson:#D62E48;--h-beige:#F4EBDD}
[data-testid="stAppViewContainer"]{background:radial-gradient(ellipse at 85% 3%,rgba(118,27,51,.16),transparent 41%),#151313;color:var(--h-beige)}
[data-testid="stHeader"]{background:rgba(21,19,19,.8)}
[data-testid="stSidebar"]{background:#100f10!important;border-right:1px solid #33272b!important}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p{color:#dbd0c6}
.block-container{max-width:1320px!important;padding-top:2rem!important}
h1,h2,h3,h4{letter-spacing:-.02em}
h2{font-size:1.55rem!important} h3{font-size:1.14rem!important}
hr{border-color:#372c2e!important}
.hirevia-hero{background:linear-gradient(120deg,#2a1e25 0%,#4d2233 51%,#8d2848 100%);border:1px solid #6d3547;border-radius:22px;padding:28px 32px;margin-bottom:27px;box-shadow:0 16px 34px #0004}
.hirevia-hero h1{font-size:2.35rem;line-height:1.1;margin:0 0 9px!important;color:#fff3e8}
.hirevia-hero p{font-size:.97rem;color:#e4cbd0;margin-bottom:12px}
.hirevia-pill{display:inline-block;border-radius:50px;padding:6px 13px;border:1px solid #9c6875;background:#ffffff0b;color:#f7dce2;font-size:.75rem;margin:4px 6px 0 0}
.hirevia-summary{background:#202c4b;border:1px solid #2e406e;padding:18px 22px;border-radius:12px;color:#c9d9ff;line-height:1.6;margin-bottom:20px}
.hirevia-caption{color:#b6a9a7;font-size:.8rem}
.hirevia-card{background:#211d1e;border:1px solid #382f31;padding:16px 18px;border-radius:12px;margin-bottom:11px;min-height:115px}
.hirevia-card strong{font-size:1.03rem;color:#f2e6d9}
.hirevia-card p{margin:.4rem 0;color:#c5b8b1;font-size:.89rem}
.hirevia-tag{display:inline-block;border-radius:5px;padding:3px 8px;background:#512630;color:#ffb6c4;font-size:.69rem;margin-right:6px}
.hirevia-category{display:inline-block;border-radius:5px;padding:3px 8px;background:#2a2629;color:#c6b9bb;font-size:.69rem}
.hirevia-status{display:inline-block;border-radius:5px;padding:3px 8px;background:#104b39;color:#9eeacc;font-size:.69rem;margin-left:5px}
.hirevia-kpi{padding:18px 20px;border:1px solid #423639;background:#1e1a1b;border-radius:12px;min-height:106px}
.hirevia-kpi .label{color:#c2b4b0;font-size:.83rem;margin-bottom:8px}
.hirevia-kpi .number{font-size:2rem;font-weight:730;color:#f6eadf}
.hirevia-side-brand{padding:7px 0 22px;display:flex;gap:12px;align-items:center}
.hirevia-logo{width:43px;height:43px;display:flex;align-items:center;justify-content:center;border-radius:11px;background:#D62E48;color:white;font-weight:800;font-size:21px}
.hirevia-side-title{color:#f7eee6;font-size:20px;font-weight:750;line-height:1.05}
.hirevia-side-title span{color:#ff677b}
.hirevia-side-subtitle{color:#a99ea0;font-size:10px;margin-top:4px}
.hirevia-nav{margin:8px 0 18px}
.hirevia-nav a{display:block;padding:12px 15px;margin-bottom:7px;border-radius:10px;text-decoration:none!important;color:#d7c9bf!important;border:1px solid transparent}
.hirevia-nav a.active{background:#54202f;border-color:#812b40!important;color:white!important}
.hirevia-step{display:flex;align-items:center;gap:11px;color:#d4c7bd;font-size:.82rem;margin:11px 0}
.hirevia-dot{height:22px;width:22px;border-radius:50%;background:#382c31;display:inline-flex;align-items:center;justify-content:center;color:#fff;font-size:11px;font-weight:700}
.hirevia-dot.done{background:#13795e}
.hirevia-dot.current{background:#D62E48}
.hirevia-footer{margin:40px 0 18px;color:#998f89;text-align:center;font-size:.78rem}
.stButton>button[kind="primary"], .stDownloadButton>button[kind="primary"]{background:linear-gradient(95deg,#ba2944,#df3854)!important;border:1px solid #ef5269!important;color:white!important;min-height:44px;border-radius:9px}
.stButton>button, .stDownloadButton>button{border-radius:9px!important}
[data-testid="stFileUploader"]{border:1px dashed #773348;border-radius:12px;background:#281b22}
textarea{background:#201e1f!important}
</style>
"""
