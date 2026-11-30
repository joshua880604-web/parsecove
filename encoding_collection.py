"""A scoped encoding collection with complete, reproducible task handoffs."""
from pathlib import Path
import base64
import html


def encoding_workflows(fixtures, copy, sample):
    layers=fixtures['layers']
    forms=fixtures['representations']
    image=fixtures['image']
    image_bytes=(Path(__file__).resolve().parent/'dist'/image['path'].lstrip('/')).read_bytes()
    data_url='data:'+image['mime']+';base64,'+base64.b64encode(image_bytes).decode('ascii')
    body='<section class="hub-section" id="workflows"><h2>Follow a complete encoding workflow</h2><p>Start with a known input and choose the matching context. Copy the examples into the linked tools; your pasted values are not carried through navigation URLs.</p>'
    body+='<article class="hub-workflow" id="percent-base64-workflow"><h3>A Base64 value inside a URL component</h3><p>This example has two known layers. In <a href="/url-encode-decode/">URL encode / decode</a>, choose Decode and URL component. Paste the percent-encoded value below. Copy that result into <a href="/base64/">Base64 decode</a>, choose the Standard alphabet, then select Decode text.</p><div class="code-grid">'
    body+=sample('Percent-encoded input','hub-percent-input',layers['input'],copy)
    body+=sample('After URL component decoding','hub-percent-result',layers['base64'],copy)
    body+='</div>'+sample('After Base64 decoding','hub-layer-text',layers['text'],copy)
    body+='<p>Only decode a layer when its source and purpose are known. A Base64URL alphabet and a percent-encoded URL value are different representations. Do not repeatedly decode an arbitrary value until it happens to look readable. For invalid alphabet, padding or UTF-8 errors, use the <a href="/guides/fix-invalid-base64/">Base64 troubleshooting guide</a>.</p></article>'

    body+='<article class="hub-workflow" id="representation-workflow"><h3>One text value, four different representations</h3><p>Start with the same complete text in each tool. These are alternative representations for different contexts, rather than four operations to apply in sequence.</p>'
    body+=sample('Original text','hub-representation-text',forms['text'],copy)
    body+='<p class="table-scroll-hint">Scroll horizontally to compare all columns.</p><div class="table-wrap hub-comparison" tabindex="0" role="region" aria-label="Text representation examples"><table><thead><tr><th scope="col">Operation and context</th><th scope="col">Complete result</th><th scope="col">Where it belongs</th></tr></thead><tbody>'
    rows=[
        ('HTML essential characters','/html-encode-decode/','html','Representing characters in HTML source; decoding does not make arbitrary markup safe.'),
        ('URL component','/url-encode-decode/','url_component','One parameter or path-segment value, using component percent encoding.'),
        ('Base64 standard alphabet','/base64/','base64','UTF-8 bytes represented in the standard Base64 alphabet.'),
        ('HEX bytes','/hex-to-text/','hex','The same UTF-8 bytes, written as two hexadecimal digits per byte.'),
    ]
    for name,path,key,meaning in rows:
        identifier='hub-representation-'+key
        body+='<tr><th scope="row"><a href="'+path+'">'+name+'</a></th><td><code id="'+identifier+'">'+html.escape(forms[key])+'</code>'+copy(identifier,'Copy example')+'</td><td>'+meaning+'</td></tr>'
    body+='</tbody></table></div><p>For the original <code>A&amp;B</code>, the UTF-8 bytes are 65, 38 and 66. HTML character references serve an HTML context; URL percent escapes serve a URI context. Base64 and HEX represent bytes. Choose the destination first, then the representation. A literal <code>+</code> remains a plus in URL component decoding; Form value decoding reads it as a space.</p><p>If the value is instead a known quoted JSON string containing escapes, use <a href="/json-unescape/">JSON unescape</a> for that string layer. The <a href="/guides/json-double-encoding/">JSON encoding-layer guide</a> explains why deleting every backslash changes the data.</p><p>The <a href="/guides/utf8-bytes-characters/#hex-vs-base64">HEX and Base64 length comparison</a> follows the same bytes through both representations. When file readers disagree about a leading EF BB BF sequence, use the <a href="/guides/utf8-bom/">UTF-8 BOM guide</a> to inspect the prefix and the receiving format.</p></article>'

    body+='<article class="hub-workflow" id="image-roundtrip-workflow"><h3>Image to Base64, then back to the original image</h3><div class="hub-image-example"><img src="'+image['path']+'" width="'+str(image['width'])+'" height="'+str(image['height'])+'" alt="Sample image: a blue card with a green circle and three light lines" loading="lazy"><div><p>Use this complete '+str(image['width'])+' × '+str(image['height'])+' PNG, '+str(len(image_bytes))+' bytes. <a href="'+image['path']+'" download="parsecove-sample.png">Download the example PNG</a>, then open it in <a href="/image-to-base64/">Image to Base64</a> and choose Data URL as the output format.</p><p>Copy the result into <a href="/base64-to-image/">Base64 to image</a> and choose Preview image. Check the PNG format and dimensions, then download the image. The decoded file contains the original image bytes.</p></div></div>'
    body+='<details class="hub-image-payload"><summary>Copy the complete example data URL</summary><p>This is the full input for the image viewer, including the image type and Base64 prefix.</p>'+sample('Complete PNG data URL','hub-image-data-url',data_url,copy)+'</details>'
    body+='<p>Image to Base64 also offers raw Base64 and HTML/CSS representations. An HTML tag or CSS declaration is not a data URL: copy the data URL itself for the image decoder. PNG, JPEG, GIF and WebP are supported; SVG and scanned-text recognition are outside these tools.</p><p>Encoding and decoding do not compress, resize or change the file format. For browser preview and download troubleshooting, read <a href="/guides/save-base64-image/">how to save a Base64 image</a>.</p></article></section>'
    return body
