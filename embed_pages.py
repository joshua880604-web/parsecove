"""Small, non-indexable calculators for explicit third-party embedding."""
from pathlib import Path
import html

EMBED_TOOLS = {'px-to-rem':'PX to REM','rem-to-px':'REM to PX','hex-to-rgba':'HEX to RGBA','css-clamp-generator':'CSS Clamp Generator'}

GUIDE_EMBEDS = {
    'guides/rem-vs-em':['px-to-rem','rem-to-px'],
    'guides/css-clamp-fluid-typography':['css-clamp-generator'],
}


def embed_discovery(body, slug, kind):
    if kind=='tool' and slug in EMBED_TOOLS:
        block='<aside class="embed-publish" id="embed-calculator" aria-labelledby="embed-publish-title"><p class="eyebrow">FOR TUTORIALS &amp; DOCUMENTATION</p><h2 id="embed-publish-title">Add this calculator to your website</h2><p>Give readers a working '+html.escape(EMBED_TOOLS[slug])+' calculator in your article or documentation. Choose a size and theme, then copy the iframe code. It starts with public defaults, without your current inputs. The embedded calculator has no advertising.</p><div class="actions"><button type="button" class="button" data-open-embed aria-haspopup="dialog" aria-controls="share-dialog" disabled>Get embed code</button><a href="/embed/'+slug+'/" target="_blank" rel="noopener">Open standalone calculator</a></div><p class="hint">Use a Custom HTML block that permits iframes. The source link is optional; the calculator processes values inside its frame.</p></aside>'
        marker='<section class="learn"'
        if marker not in body:raise ValueError('Missing reference insertion point: '+slug)
        return body.replace(marker,block+marker,1)
    if kind=='guide' and slug in GUIDE_EMBEDS:
        links=''.join('<a class="button" href="/'+tool+'/#embed-calculator">'+html.escape(EMBED_TOOLS[tool])+' embed</a>' for tool in GUIDE_EMBEDS[slug])
        block='<aside class="embed-publish" aria-labelledby="embed-publish-title"><p class="eyebrow">PUBLISH THIS WORKFLOW</p><h2 id="embed-publish-title">Let readers try the calculation</h2><p>Add an interactive calculator alongside your tutorial. Open its embed options to choose a size and theme, preview it and copy the HTML. It uses public defaults, without carrying values from this guide or your tool session.</p><div class="actions">'+links+'</div><p class="hint">The standalone embeds have no advertising. Your publishing platform must allow custom iframes.</p></aside>'
        if '</article>' not in body:raise ValueError('Missing guide insertion point: '+slug)
        return body.replace('</article>',block+'</article>',1)
    return body


def embed_settings(slug):
    return {'tool':slug,'path':'/embed/'+slug+'/','title':EMBED_TOOLS[slug]+' — ParseCove'} if slug in EMBED_TOOLS else None


def embed_panel():
    return '''<section id="share-embed-panel" role="tabpanel" aria-labelledby="share-tab-embed" hidden><p id="embed-intro" class="embed-intro">Add a working calculator to your website. It starts with public defaults; your current inputs and results are not included.</p><div class="embed-options"><div><label for="embed-width">Width</label><select id="embed-width"><option value="responsive">Responsive (100%)</option><option value="360">360 pixels</option><option value="600">600 pixels</option></select></div><div><label for="embed-height">Height</label><select id="embed-height"><option value="560">560 pixels</option><option value="680" selected>680 pixels</option><option value="800">800 pixels</option></select></div><div class="embed-theme-option"><label for="embed-theme">Appearance</label><select id="embed-theme"><option value="light">Light</option><option value="dark">Dark</option><option value="auto">System</option></select></div></div><p id="embed-theme-note" class="embed-theme-note" hidden>System follows each visitor’s device preference.</p><label class="embed-credit"><input type="checkbox" id="embed-credit" checked> Include an optional source link below the tool</label><label for="embed-code">HTML embed code</label><textarea id="embed-code" class="mono" rows="5" readonly spellcheck="false"></textarea><div class="share-actions"><button type="button" class="button primary" id="embed-copy">Copy embed code</button><button type="button" class="button" id="embed-preview" aria-expanded="false" aria-controls="embed-preview-slot">Show live preview</button></div><p class="embed-note">Paste into a Custom HTML block or your page's HTML. Your editor must allow iframes; smaller heights can scroll inside the frame.</p><div id="embed-preview-slot" class="embed-preview-slot" hidden></div></section>'''


def mini_page(slug, title):
    color=slug=='hex-to-rgba';rem=slug=='rem-to-px';clamp=slug=='css-clamp-generator'
    if clamp:
        form='''<p class="hint">Build one bounded fluid font rule for your own layout. The main tool also offers design-token batches and a browser preview.</p><div class="embed-fields"><div><label for="embed-input">Starting font size</label><input id="embed-input" type="number" min="0.01" max="1000" step="any" value="16" disabled></div><div><label for="embed-clamp-end">Ending font size</label><input id="embed-clamp-end" type="number" min="0.01" max="1000" step="any" value="32" disabled></div><div><label for="embed-input-unit">Font size input unit</label><select id="embed-input-unit" disabled><option value="px">px</option><option value="rem">rem</option></select></div><div><label for="embed-output-unit">CSS output unit</label><select id="embed-output-unit" disabled><option value="rem">rem</option><option value="px">px</option></select></div><div><label for="embed-min-width">Smaller width (CSS px)</label><input id="embed-min-width" type="number" min="100" max="10000" step="1" value="400" disabled></div><div><label for="embed-max-width">Larger width (CSS px)</label><input id="embed-max-width" type="number" min="100" max="10000" step="1" value="1200" disabled></div><div><label for="embed-root">Reference root (px)</label><input id="embed-root" type="number" min="1" max="100" step="any" value="16" aria-describedby="embed-root-note" disabled></div><div><label for="embed-width-unit">Width reference</label><select id="embed-width-unit" disabled><option value="vw">Viewport (vw)</option><option value="cqw">Query container (cqw)</option></select></div></div><p id="embed-root-note" class="hint">Use the computed root of the layout receiving this CSS. The calculator does not inspect or change the host page.</p><label for="embed-output">CSS to apply in your layout</label><textarea id="embed-output" rows="5" readonly spellcheck="false">.fluid-text {
  font-size: clamp(1rem, calc(0.5rem + 2vw), 2rem);
}</textarea><button class="button" data-embed-copy="embed-output" disabled>Copy CSS</button><p id="embed-reference" class="hint">At a 16px reference root: 400px width gives 16px; 800px gives 24px; 1200px gives 32px.</p><p id="embed-container-note" class="hint" hidden>Place .fluid-text inside .fluid-container. cqw uses an eligible query container; without one, CSS can fall back to the small viewport. The generated wrapper uses horizontal writing mode.</p>'''
    elif color:
        form='''<div class="embed-fields"><div><label for="embed-input">HEX color</label><input id="embed-input" value="#244cda" spellcheck="false" disabled></div><div><label for="embed-alpha">Opacity</label><input id="embed-alpha" type="number" min="0" max="1" step="any" value="0.5" disabled></div></div><p id="embed-alpha-note" class="hint">4- and 8-digit HEX supply their own alpha.</p><div class="embed-swatch" aria-label="Transparency preview"><div id="embed-fill"></div></div><label for="embed-output">RGBA</label><textarea id="embed-output" rows="2" readonly>rgba(36, 76, 218, 0.5)</textarea><button class="button" data-embed-copy="embed-output" disabled>Copy RGBA</button><label for="embed-hex-output">Nearest 8-digit HEX</label><input id="embed-hex-output" value="#244CDA80" readonly><button class="button secondary" data-embed-copy="embed-hex-output" disabled>Copy HEX</button>'''
    else:
        form='''<div class="embed-fields"><div><label for="embed-root">Root font size (px)</label><input id="embed-root" type="number" min="0.01" max="10000" step="any" value="16" disabled></div><div><label for="embed-precision">Decimal places</label><select id="embed-precision" disabled><option>0</option><option>2</option><option selected>4</option><option>6</option><option>8</option></select></div></div><label for="embed-input">'''+('REM values' if rem else 'Pixels')+'''</label><textarea id="embed-input" rows="2" spellcheck="false" disabled>'''+('1.5' if rem else '24')+'''</textarea><p class="hint">Numbers without units. Separate a list with spaces, commas or new lines; up to 1,000 values.</p><label for="embed-output">'''+('Pixels' if rem else 'REM')+''' result</label><textarea id="embed-output" rows="3" readonly>'''+('24px' if rem else '1.5rem')+'''</textarea><button class="button" data-embed-copy="embed-output" disabled>Copy result</button>'''
    return '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'''+title+''' — ParseCove embed</title><meta name="description" content="An embeddable '''+title+''' calculator with local conversion."><meta name="robots" content="noindex,follow"><link rel="canonical" href="https://parsecove.com/'''+slug+'''/"><script src="/assets/embed-theme.js"></script><link rel="stylesheet" href="/assets/embed.css"><script type="module" src="/assets/embed-tool.js"></script></head><body data-embed-tool="'''+slug+'''"><main><header><span class="embed-brand">ParseCove</span><span class="hint">Runs locally</span></header><h1>'''+html.escape(title)+'''</h1>'''+form+'''<p id="embed-status" role="status" aria-live="polite">JavaScript enables conversion and copying.</p><p id="embed-error" role="alert" hidden></p><noscript><p class="hint">Enable JavaScript to change values or apply a theme. The default Light example remains readable.</p></noscript><footer>Values stay in this frame. No input uploads.</footer></main></body></html>'''


def write_embed_pages(dist):
    for slug,title in EMBED_TOOLS.items():
        folder=Path(dist)/'embed'/slug;folder.mkdir(parents=True,exist_ok=True)
        (folder/'index.html').write_text(mini_page(slug,title))
    (Path(dist)/'_headers').write_text("""/embed/*
  X-Robots-Tag: noindex, follow
  Referrer-Policy: no-referrer
  Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self'; style-src-attr 'unsafe-inline'; img-src 'self' data:; connect-src 'none'; frame-ancestors *; base-uri 'none'; form-action 'none'; object-src 'none'
  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=()
""")
