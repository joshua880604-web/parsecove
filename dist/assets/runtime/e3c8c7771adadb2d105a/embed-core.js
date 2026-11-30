import {sharePayload} from './share-core.js';
const TOOLS=new Set(['px-to-rem','rem-to-px','hex-to-rgba']);
const escape=value=>String(value).replace(/&/g,'&amp;').replace(/"/g,'&quot;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
export function embedCode(page,{width='responsive',height=680,credit=true}={}){
 sharePayload(page);const data=page.embed;
 if(!data||!TOOLS.has(data.tool)||data.path!==`/embed/${data.tool}/`||page.url!==`https://parsecove.com/${data.tool}/`)throw Error('This page has no supported embed.');
 if(!['responsive','360','600'].includes(width)||![560,680,800].includes(height)||typeof credit!=='boolean')throw Error('Choose the listed embed dimensions and source-link option.');
 const frameWidth=width==='responsive'?'100%':width,style=width==='responsive'?'width:100%;max-width:720px;border:0;':`width:${width}px;max-width:100%;border:0;`;
 const frame=`<iframe src="https://parsecove.com${data.path}" title="${escape(data.title)}" width="${frameWidth}" height="${height}" loading="lazy" referrerpolicy="no-referrer" allow="clipboard-write" sandbox="allow-scripts allow-same-origin" style="${style}"></iframe>`;
 const code=frame+(credit?`\n<p><a href="${page.url}" target="_blank" rel="nofollow noopener">${escape(data.title)}</a></p>`:'');
 return {code,path:data.path,title:data.title,width:frameWidth,height,style};
}
