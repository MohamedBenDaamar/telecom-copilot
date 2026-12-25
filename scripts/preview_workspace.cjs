// Export the actual styled DOM from the offline regression run. No API calls in this file.
const fs = require('node:fs');
const path = require('node:path');
module.exports = function preview(views) {
  const dir = 'frontend/.next/static/css';
  const css = fs
    .readdirSync(dir)
    .filter((file) => file.endsWith('.css'))
    .map((file) => fs.readFileSync(path.join(dir, file), 'utf8'))
    .join('\n')
    .replace(/@font-face\{[^}]+\}/g, '')
    .replace(
      /url\([^)]*signal[^)]*\.webp\)/g,
      () => 'url(data:image/webp;base64,' + fs.readFileSync('frontend/app/signal.webp', 'base64') + ')',
    );
  if (!css.includes('data:image/webp')) throw Error('Build the frontend first.');
  const font = 'frontend/node_modules/@fontsource-variable/inter/';
  const html = `<!doctype html><html lang="fr"><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TelecomCopilot · Aperçu</title>
<style>
body{margin:0;background:#e8e5f2;display:flex;flex-direction:column;height:100dvh;font:13px system-ui;color:#27203a}
nav{display:flex;align-items:center;gap:8px;justify-content:center;flex-wrap:wrap;padding:7px}
button{cursor:pointer;background:white;border:0;border-radius:7px;font:inherit;padding:7px 10px;color:inherit}
button[aria-pressed=true]{background:#352867;color:white}
iframe{border:0;display:block;width:100%;min-height:0;flex:1;align-self:center}
@media(max-width:600px){b{width:100%;text-align:center}}
</style>
<nav><b>Aperçu hors ligne · Exemple M6</b>
<button>Accueil</button><button>Réponse</button><button>Sources</button>
<button id="mobile" aria-pressed="false">Mobile</button></nav>
<iframe title="Aperçu statique de TelecomCopilot" sandbox=""></iframe>
<template id="design"><style>
/* ${fs.readFileSync(font + 'LICENSE', 'utf8')} */
@font-face{font-family:'Inter Variable';font-weight:100 900;src:url(data:font/woff2;base64,${fs.readFileSync(font + 'files/inter-latin-wght-normal.woff2', 'base64')})}
${css}
.shell button,.shell a,.shell input,.shell textarea{pointer-events:none}
</style></template>
${views.map((view) => '<template class="view">' + view + '</template>').join('\n')}
<script>
const frame=document.querySelector('iframe'),buttons=Array.from(document.querySelectorAll('button')),mobile=buttons.pop();
const views=document.querySelectorAll('.view');
function show(i){
 buttons.forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)));
 frame.srcdoc='<!doctype html><html lang="fr"><meta charset="utf-8">'+document.querySelector('#design').innerHTML+'<body inert>'+views[i].innerHTML+'</body></html>';
}
buttons.forEach((b,i)=>b.onclick=()=>show(i));
mobile.onclick=()=>{const small=mobile.getAttribute('aria-pressed')==='false';mobile.setAttribute('aria-pressed',String(small));frame.style.maxWidth=small?'390px':'100%'};
show(0)
</script></html>`;
  fs.mkdirSync('output/preview', { recursive: true });
  fs.writeFileSync('output/preview/TelecomCopilot.html', html);
};
