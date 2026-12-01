import {decodeHTML,decodeHTMLAttribute,decodeHTMLStrict,encodeNonAsciiHTML} from './vendor/entities.js';
import {encodingInput,encodingOutput} from './encoding-core.js';
export function htmlEncode(value,style='essential'){
 const raw=encodingInput(value);
 if(!['essential','ascii'].includes(style))throw Error('Choose an HTML encoding style.');
 if(raw.includes('\0'))throw Error('HTML cannot represent U+0000 without replacement. Remove the NUL character before encoding.');
 const map={'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'};
 const encoded=style==='ascii'?encodeNonAsciiHTML(raw):raw.replace(/[&<>"']/g,c=>map[c]);
 if(decodeHTML(encoded)!==raw)throw Error('HTML character-reference rules would change a control character in this encoding style. Use Essential characters to preserve non-ASCII text.');
 return encodingOutput(encoded);
}
export function htmlDecode(value,context='text'){
 const raw=encodingInput(value),decode={text:decodeHTML,attribute:decodeHTMLAttribute,terminated:decodeHTMLStrict}[context];
 if(!Object.hasOwn({text:1,attribute:1,terminated:1},context))throw Error('Choose an HTML entity decoding context.');
 return encodingOutput(decode(raw));
}
