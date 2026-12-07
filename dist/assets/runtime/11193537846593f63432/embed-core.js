import {sharePayload} from './share-core.js';
const TOOLS=new Set(['px-to-rem','rem-to-px','hex-to-rgba','css-clamp-generator','unix-timestamp-converter','hex-to-rgb','url-encode-decode','base64']);
const escape=value=>String(value).replace(/&/g,'&amp;').replace(/"/g,'&quot;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
export function embedCode(page,{width='responsive',height=680,credit=true,theme='light'}={}){
 sharePayload(page);const data=page.embed;
 if(!data||!TOOLS.has(data.tool)||data.path!==`/embed/${data.tool}/`||page.url!==`https://parsecove.com/${data.tool}/`)throw Error('This page has no supported embed.');
 if(!['responsive','360','600'].includes(width)||![560,680,800].includes(height)||typeof credit!=='boolean'||!['light','dark','auto'].includes(theme))throw Error('Choose the listed dimensions, appearance and source-link option.');
 const frameWidth=width==='responsive'?'100%':width,scheme=theme==='auto'?'light dark':theme;
 const style=(width==='responsive'?'width:100%;max-width:720px;border:0;':`width:${width}px;max-width:100%;border:0;`)+`color-scheme:${scheme};`;
 const src=data.path+'#theme='+theme;
 const frame=`<iframe src="https://parsecove.com${src}" title="${escape(data.title)}" width="${frameWidth}" height="${height}" loading="lazy" referrerpolicy="no-referrer" allow="clipboard-write" sandbox="allow-scripts allow-same-origin" style="${style}"></iframe>`;
 const code=frame+(credit?`\n<p><a href="${page.url}" target="_blank" rel="nofollow noopener">${escape(data.title)}</a></p>`:'');
 return {code,path:data.path,src,theme,title:data.title,width:frameWidth,height,style};
}

export function embedExample(page,options={}){
 const result=embedCode(page,options),title=escape(result.title);
 const scheme=result.theme==='auto'?'light dark':result.theme;
 const text=`<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="robots" content="noindex,follow">
  <meta name="referrer" content="no-referrer">
  <title>${title} — Embed example</title>
  <style>
    :root { color-scheme: ${scheme}; }
    * { box-sizing: border-box; }
    body { margin: 0; color: CanvasText; background: Canvas; font: 16px/1.6 system-ui, sans-serif; }
    main { max-width: 760px; margin: auto; padding: 20px; }
    h1 { font-size: 24px; line-height: 1.3; overflow-wrap: anywhere; }
    p { overflow-wrap: anywhere; }
    iframe { display: block; }
  </style>
</head>
<body>
<main>
  <h1>${title}</h1>
  <p>Serve this example as a web page to preview it. It loads a calculator from ParseCove and needs an internet connection. It starts with public defaults, without your main-tool inputs or results.</p>
  <!-- Paste the iframe and optional source link below into an existing article or Custom HTML block. -->
${result.code}
  <p>This complete example page is marked noindex. Use the iframe snippet in your own article; your editor must allow external iframes. Short frames scroll internally.</p>
</main>
</body>
</html>
`;
 return {text,filename:`parsecove-${page.embed.tool}-embed.html`,mime:'text/html;charset=utf-8'};
}
