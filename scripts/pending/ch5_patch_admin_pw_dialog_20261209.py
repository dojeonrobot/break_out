"""2026-12-09 (사용자: 관리자 비번 칠 때 비번 안 보이게): 브라우저 prompt(글자가 그대로 보임) 두 곳을
가려진 입력칸이 있는 작은 창(askPw)으로 바꾼다.  python -I -X utf8 ch5_patch_admin_pw_dialog_20261209.py (한 번만)"""
import io, pathlib, sys
P = pathlib.Path(__file__).resolve().parents[2] / 'chapter05/index.html'
s = io.open(P, encoding='utf-8', newline='').read()
if 'function askPw' in s: sys.exit('already applied')
R = [
 ("\n</style></head><body>",
  "\n/* 2026-12-09 password dialog: the admin password is typed into a masked field instead of the browser prompt. Above the admin button (250) and the dashboard (260). */\n"
  "#pwDlg{position:fixed;inset:0;z-index:270;display:grid;place-items:center;padding:16px;background:rgba(10,18,28,.5)}"
  "#pwDlg form{display:grid;gap:14px;width:min(360px,100%);padding:22px;border-radius:14px;background:#fff;color:#16202b;border:1px solid rgba(22,32,43,.12);box-shadow:0 24px 60px -28px rgba(10,20,40,.6);font-family:var(--sans)}"
  "#pwDlg label{font-size:15px;font-weight:700;line-height:1.5;word-break:keep-all}"
  "#pwDlg input{height:48px;padding:0 14px;border-radius:10px;border:1px solid rgba(22,32,43,.28);background:#fff;color:#16202b;font:600 18px var(--sans);letter-spacing:.12em}"
  "#pwDlg input:focus-visible{outline:2px solid #0e4a84;outline-offset:2px}"
  "#pwDlg .row{display:flex;gap:8px;justify-content:flex-end}"
  "#pwDlg button{min-height:44px;padding:0 18px;border-radius:10px;border:1px solid rgba(22,32,43,.2);background:#fff;color:#16202b;font:700 14px var(--sans);cursor:pointer}"
  "#pwDlg button[type=submit]{background:#0e4a84;border-color:#0e4a84;color:#fff}"
  "#pwDlg button:active{transform:scale(.98)}#pwDlg button:focus-visible{outline:2px solid #0e4a84;outline-offset:2px}"
  "\n</style></head><body>"),
 ("$('adminBtn').onclick = async ()=>{",
  "/* asks for a password in a masked field; resolves to the typed text, or null when cancelled (Esc, 취소, a tap outside) */\n"
  "function askPw(msg){ return new Promise(res=>{ const old = document.getElementById('pwDlg'); if(old) old.remove();\n"
  "  const d = document.createElement('div'); d.id = 'pwDlg'; d.setAttribute('role', 'dialog'); d.setAttribute('aria-modal', 'true');\n"
  "  d.innerHTML = '<form><label for=\"pwIn\"></label><input id=\"pwIn\" type=\"password\" autocomplete=\"off\" autocapitalize=\"off\" spellcheck=\"false\" enterkeyhint=\"done\"><div class=\"row\"><button type=\"button\" data-x>취소</button><button type=\"submit\">확인</button></div></form>';\n"
  "  d.querySelector('label').textContent = msg; const inp = d.querySelector('input'), back = document.activeElement;\n"
  "  const done = v=>{ d.remove(); try{ back && back.focus && back.focus(); }catch(e){} res(v); };\n"
  "  d.querySelector('form').onsubmit = e=>{ e.preventDefault(); done(inp.value); };\n"
  "  d.querySelector('[data-x]').onclick = ()=> done(null);\n"
  "  d.addEventListener('pointerdown', e=>{ if(e.target === d) done(null); });\n"
  "  d.addEventListener('keydown', e=>{ e.stopPropagation(); if(e.key === 'Escape') done(null); });\n"
  "  d.addEventListener('keyup', e=> e.stopPropagation()); d.addEventListener('keypress', e=> e.stopPropagation());\n"
  "  document.body.appendChild(d); inp.focus(); }); }\n"
  "$('adminBtn').onclick = async ()=>{"),
 ("if(!ADMIN_KEY){ const k = prompt('관리자 비밀번호'); if(k==null) return; ADMIN_KEY = k.trim(); }",
  "if(!ADMIN_KEY){ const k = await askPw('관리자 비밀번호'); if(k==null) return; ADMIN_KEY = k.trim(); }"),
 ("if(!key){ key = prompt('같이 다니는 선생님께 비밀번호를 받아 입력하세요.'); if(key == null) return; key = key.trim(); if(!key) return; }",
  "if(!key){ key = await askPw('같이 다니는 선생님께 비밀번호를 받아 입력하세요.'); if(key == null) return; key = key.trim(); if(!key) return; }"),
]
for a, b in R:
    if s.count(a) != 1: sys.exit('not unique or missing: ' + a[:60])
    s = s.replace(a, b)
io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('applied', len(R))
