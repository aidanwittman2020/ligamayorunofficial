"""Pone el mismo encabezado y el layout compartido (site/layout.css) en todas las páginas del sitio.

Se corre al final, después de generate.py y jugadores.py: reemplaza el <header class="top"> de cada
página por el encabezado único (menú de compu + botones 14 Grandes / Nacional) y enlaza /layout.css.
La página de inicio (site/index.html) ya trae su propio encabezado; solo se le enlaza el CSS.
"""
import os
import re

SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'site')
CSS_V = '26'
LINK = f'<link rel="stylesheet" href="/layout.css?v={CSS_V}" id="lay">'

MENU_14 = [('Inicio', '/#inicio'), ('Tabla', '/#tabla'), ('Juegos', '/#juegos'), ('Playoffs', '/#playoffs'), ('Equipos', '/#equipos'),
           ('Líderes', '/#stats'), ('Jugadores', '/jugadores/'), ('Historia', '/historia/'), ('Más', '/#mas')]
MENU_NAC = [('Inicio', '/nacional/#inicio'), ('Tabla', '/nacional/#tabla'), ('Juegos', '/nacional/#juegos'), ('Playoffs', '/nacional/#playoffs'), ('Equipos', '/nacional/#equipos'),
            ('Líderes', '/nacional/#stats'), ('Jugadores', '/jugadores/'), ('Historia', '/historia/'), ('Más', '/nacional/#mas')]

MENU_LFA = [('Inicio', '/lfa/'), ('Tabla', '/lfa/#tabla'), ('Juegos', '/lfa/#juegos'), ('Equipos', '/lfa/#equipos'), ('Draft', '/lfa/draft/'), ('De la ONEFA', '/lfa/de-la-onefa/'), ('Historia', '/lfa/historia/'), ('Más', '/lfa/mas/')]


def lfa_on(path):
    for pre, u in (('lfa/draft/', '/lfa/draft/'), ('lfa/equipos/', '/lfa/#equipos'), ('lfa/de-la-onefa/', '/lfa/de-la-onefa/'), ('lfa/historia/', '/lfa/historia/'), ('lfa/mas/', '/lfa/mas/')):
        if path.startswith(pre):
            return u
    return '/lfa/'


def lgsw(lfa):
    """Pestañita junto al logo (compu) y menú con flechita (celular) para cambiar entre Liga Mayor Unofficial y LFA Unofficial."""
    tab = ('<a class="lgsw" href="/" title="Ir a Liga Mayor Unofficial (ONEFA)">Liga Mayor</a>' if lfa
           else '<a class="lgsw" href="/lfa/" title="Ir a LFA Unofficial (liga profesional)">LFA</a>')
    ck = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" aria-hidden="true"><path d="M5 12l5 5 9-10"/></svg>'
    dd = ('<details class="lgdd"><summary aria-label="Cambiar de liga" title="Cambiar de liga"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></summary>'
          '<div class="lgmenu">'
          + (f'<a href="/"><b>Liga Mayor <span>Unofficial</span></b><small>ONEFA · 14 Grandes y Nacional</small></a><a href="/lfa/" class="on" aria-current="true"><b>LFA <span>Unofficial</span></b><small>Liga profesional</small>{ck}</a>' if lfa
             else f'<a href="/" class="on" aria-current="true"><b>Liga Mayor <span>Unofficial</span></b><small>ONEFA · 14 Grandes y Nacional</small>{ck}</a><a href="/lfa/"><b>LFA <span>Unofficial</span></b><small>Liga profesional</small></a>')
          + '</div></details>')
    return tab + dd


FIT_JS = '''<script id="fit-nav">document.addEventListener('click',e=>{document.querySelectorAll('details.lgdd[open]').forEach(d=>{if(!d.contains(e.target))d.open=false})});(function(){const n=document.getElementById('topnav');if(!n)return;
const hi=n.querySelector('a[href="/historia/"]');
function fit(){n.style.gap='';if(hi)hi.style.display='';if(innerWidth<769)return;let g=parseFloat(getComputedStyle(n).columnGap)||28;
while(n.scrollWidth>n.clientWidth+1&&g>12){g-=2;n.style.gap=g+'px'}
if(n.scrollWidth>n.clientWidth+1&&hi){hi.style.display='none';n.style.gap='';g=parseFloat(getComputedStyle(n).columnGap)||28;while(n.scrollWidth>n.clientWidth+1&&g>12){g-=2;n.style.gap=g+'px'}}}
fit();addEventListener('resize',fit);document.fonts&&document.fonts.ready.then(fit)})();
['pageswap','pagereveal'].forEach(t=>addEventListener(t,e=>{const v=e.viewTransition;if(v){v.ready.catch(()=>{});v.finished.catch(()=>{});v.updateCallbackDone&&v.updateCallbackDone.catch(()=>{})}}));</script>'''

NAC_JS = '''<script id="lay-nac">(function(){const ok=['inicio','mas','tabla','juegos','equipos','stats','playoffs','info'];
function sync(){const t=typeof tab!=='undefined'?tab:'';document.querySelectorAll('#topnav a').forEach(a=>{const h=a.getAttribute('href');a.classList.toggle('on',h==='/nacional/#'+t)})}
addEventListener('hashchange',()=>{const h=location.hash.slice(1);if(ok.includes(h)){tab=h;autoTab=false;document.getElementById('sheet')&&(document.getElementById('sheet').hidden=true);render();scrollTo(0,0)}sync()});
try{const r0=render;render=function(){r0.apply(this,arguments);sync()}}catch(e){}
sync()})();</script>'''


ICONS = {'inicio': '<path d="M4 11l8-7 8 7v9h-5v-6H9v6H4z"/>', 'tabla': '<path d="M4 6h16M4 12h16M4 18h16"/>',
         'juegos': '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M9 3v4M15 3v4"/>',
         'equipos': '<path d="M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6z"/>', 'stats': '<path d="M5 20V11M12 20V5M19 20v-6"/>',
         'onefa': '<circle cx="12" cy="7" r="3.5"/><path d="M5 21c0-4 3-7 7-7s7 3 7 7"/>', 'hist': '<path d="M5 4h11l3 3v13H5z"/><path d="M9 10h6M9 14h6"/>',
         'mas': '<circle cx="5" cy="12" r="1.3"/><circle cx="12" cy="12" r="1.3"/><circle cx="19" cy="12" r="1.3"/>'}


def bottom(path):
    """Barra inferior del celular (la misma de la portada) para las páginas interiores."""
    if path.startswith('lfa/'):
        on = {'/lfa/#equipos': 'equipos', '/lfa/draft/': 'stats', '/lfa/de-la-onefa/': 'mas', '/lfa/historia/': 'mas', '/lfa/mas/': 'mas'}.get(lfa_on(path), 'inicio')
        items = [('inicio', 'Inicio', '/lfa/'), ('tabla', 'Tabla', '/lfa/#tabla'), ('juegos', 'Juegos', '/lfa/#juegos'), ('equipos', 'Equipos', '/lfa/#equipos'),
                 ('stats', 'Draft', '/lfa/draft/'), ('mas', 'Más', '/lfa/mas/')]
        return ('<nav class="btm" aria-label="Secciones">' + ''.join(
            f'<a href="{u}"{" aria-current=\"page\"" if k == on else ""}><svg viewBox="0 0 24 24" aria-hidden="true">{ICONS[k]}</svg>{t}</a>' for k, t, u in items) + '</nav>')
    nac = path.startswith('nacional/') or '/nacional/' in path
    base = '/nacional/' if nac else '/'
    on = 'juegos' if path.startswith('juegos/') else 'equipos' if path.startswith('equipos/') else 'mas'
    items = [('inicio', 'Inicio'), ('tabla', 'Tabla'), ('juegos', 'Juegos'), ('equipos', 'Equipos'), ('stats', 'Líderes'), ('mas', 'Más')]
    return ('<nav class="btm" aria-label="Secciones">' + ''.join(
        f'<a href="{base}#{k}"{" aria-current=\"page\"" if k == on else ""}><svg viewBox="0 0 24 24" aria-hidden="true">{ICONS[k]}</svg>{t}</a>' for k, t in items) + '</nav>')


def header(path):
    if path.startswith('lfa/'):
        on = lfa_on(path)
        links = ''.join(f'<a href="{u}"{" class=\"on\"" if u == on else ""}>{t}</a>' for t, u in MENU_LFA)
        return (f'<header class="top"><div class="in"><a class="brand" href="/lfa/">LFA <span>Unofficial</span></a>{lgsw(True)}'
                f'<nav class="topnav" id="topnav" aria-label="Secciones de la LFA">{links}</nav></div></header>')
    nac = path.startswith('nacional/') or '/nacional/' in path
    menu = MENU_NAC if nac else MENU_14
    if path.startswith('jugadores/'):
        on = '/jugadores/'
    elif path.startswith('historia/'):
        on = '/historia/'
    elif path.startswith('equipos/'):
        on = '/#equipos'
    elif path.startswith('juegos/'):
        on = '/#juegos'
    elif nac:
        on = '/nacional/#inicio'
    else:
        on = ''
    ON = ' class="on"'
    links = ''.join(f'<a href="{u}"{ON if u == on else ""}>{t}</a>' for t, u in menu)
    srch = ('<a class="hsrch" href="/jugadores/?buscar" aria-label="Buscar jugador" title="Buscar jugador"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" '
            'stroke="currentColor" stroke-width="2.4" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5L21 21"/></svg></a>')
    confs = f'<div class="confs">{srch}<a href="/"{"" if nac else ON}>14 Grandes</a><a href="/nacional/"{ON if nac else ""}>Nacional</a></div>'
    app = ' data-app="1"' if nac else ''
    return (f'<header class="top"{app}><div class="in"><a class="brand" href="/">Liga Mayor <span>Unofficial</span></a>{lgsw(False)}'
            f'<nav class="topnav" id="topnav" aria-label="Secciones">{links}</nav>{confs}</div></header>')


SHARE_JS = ('<script id="share-bar">(function(){const m=document.querySelector(\'meta[property="og:image"]\');if(!m)return;const img=m.content;if(new URL(img).pathname==="/og.png")return;'
            'const anc=document.getElementById("tfav")||document.querySelector(".ph,.gm-top,.hero");if(!anc)return;'
            'const box=document.createElement("div");box.className="shbar";'
            'const t=document.title.split(" | ")[0],u=location.href.split("#")[0],f=(new URL(img).pathname.split("/").filter(Boolean).slice(-2,-1)[0]||"liga-mayor")+".png";'
            'box.innerHTML=\'<button type="button" class="shb" data-s="1"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="M8.6 13.5l6.8 4M15.4 6.5l-6.8 4"/></svg>Compartir</button>\'+'
            '\'<a class="shb" download="\'+f+\'" href="\'+new URL(img).pathname+\'"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><path d="M12 4v11M7 10l5 5 5-5M5 20h14"/></svg>Descargar<span class="shw"> imagen</span></a><span class="shok" hidden>Link copiado</span>\';'
            'const fv=document.getElementById("tfav");if(fv){fv.parentNode.insertBefore(box,fv);box.insertBefore(fv,box.firstChild)}else anc.insertAdjacentElement("afterend",box);'
            'box.querySelector("[data-s]").addEventListener("click",async()=>{try{if(navigator.share){let d={title:t,url:u};'
            'try{const r=await fetch(new URL(img).pathname);const bl=await r.blob();const fl=new File([bl],f,{type:"image/png"});if(navigator.canShare&&navigator.canShare({files:[fl]}))d.files=[fl]}catch(e){}'
            'await navigator.share(d);return}await navigator.clipboard.writeText(u);const ok=box.querySelector(".shok");ok.hidden=false;setTimeout(()=>ok.hidden=true,2000)}catch(e){}})})()</script>'
            '<style id="share-css">.shbar{display:flex;flex-wrap:wrap;gap:8px;align-items:stretch;margin:12px 0 4px}.shbar .tfav{margin:0!important;display:inline-flex!important;align-items:center}@media (max-width:480px){.shbar .shw{display:none}.shbar{gap:6px;flex-wrap:nowrap}.shb,.shbar .tfav{padding:8px 9px!important;font-size:12.5px!important;letter-spacing:.03em!important;white-space:nowrap}.shb svg{width:14px;height:14px}}@media (max-width:370px){.shbar{flex-wrap:wrap}}.shb{display:inline-flex;align-items:center;gap:6px;font:inherit;font-family:var(--display,"Barlow Condensed"),sans-serif;font-weight:700;font-size:14px;letter-spacing:.05em;text-transform:uppercase;'
            'background:var(--surface,transparent);color:var(--ink);border:1px solid var(--line);border-radius:4px;padding:8px 12px;cursor:pointer;text-decoration:none}.shb:hover{border-color:var(--accent)}.shok{font-size:13px;color:var(--accent);font-weight:700}</style>')


def main():
    n = 0
    for root, _, files in os.walk(SITE):
        for f in files:
            if not f.endswith('.html') or f.startswith('google'):
                continue
            fp = os.path.join(root, f)
            rel = os.path.relpath(fp, SITE).replace(os.sep, '/')
            h = open(fp, encoding='utf-8').read()
            new = re.sub(r'<link rel="stylesheet" href="/layout\.css[^"]*" id="lay">', '', h)
            # rendimiento: fuentes sin cursivas que no se usan, preconnect a fonts.gstatic.com y Analytics después de cargar
            new = new.replace('family=Barlow+Condensed:ital,wght@0,500;0,600;0,700;0,800;1,700;1,800', 'family=Barlow+Condensed:wght@500;600;700;800')
            if 'fonts.googleapis.com' in new and 'href="https://fonts.gstatic.com"' not in new:
                new = new.replace('<link rel="preconnect" href="https://fonts.googleapis.com">', '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>', 1)
            new = new.replace('<script async src="https://www.googletagmanager.com/gtag/js?id=G-VFD5Y2D5PC"></script>',
                              '<script>addEventListener(\'load\',()=>setTimeout(()=>{const s=document.createElement(\'script\');s.async=true;s.src=\'https://www.googletagmanager.com/gtag/js?id=G-VFD5Y2D5PC\';document.head.appendChild(s)},1200))</script>')
            new = new.replace('</head>', LINK + '</head>', 1)
            if rel != 'index.html':
                new = re.sub(r'<header class="top".*?</header>', lambda m: header(rel), new, count=1, flags=re.S)
            elif 'class="lgsw"' not in new:
                new = re.sub(r'(<header class="top">.*?</h1>)', lambda m: m.group(1) + lgsw(False), new, count=1, flags=re.S)
            new = re.sub(r'<script id="fit-nav">.*?</script>', '', new, flags=re.S)
            new = new.replace('</body>', FIT_JS + '</body>', 1)
            new = re.sub(r'<script id="share-bar">.*?</script><style id="share-css">.*?</style>', '', new, flags=re.S)
            if rel not in ('index.html', 'nacional/index.html'):
                new = new.replace('</body>', SHARE_JS + '</body>', 1)
            new = re.sub(r'<nav class="btm".*?</nav>', '', new, flags=re.S)
            if rel not in ('index.html', 'nacional/index.html') and '</body>' in new:
                new = new.replace('</body>', bottom(rel) + '</body>', 1)
            if rel == 'nacional/index.html':
                new = re.sub(r'<script id="lay-nac">.*?</script>', '', new, flags=re.S)
                new = new.replace('</body>', NAC_JS + '</body>', 1)
            if new != h:
                open(fp, 'w', encoding='utf-8').write(new)
                n += 1
    print(f'layout: {n} páginas actualizadas')


if __name__ == '__main__':
    main()
