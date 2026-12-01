import {sharePayload,citationPayload} from './share-core.js';

const line=value=>String(value).replace(/[\r\n]+/g,' ').trim();
const markdownText=value=>line(value).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/([\\`*_{}\[\]#])/g,'\\$1');

export function pageExport(page,format='markdown'){
 const data=sharePayload(page);
 if(!['tool','guide'].includes(page.kind)||!['markdown','text'].includes(format))throw Error('Choose a tool or guide and a listed export format.');
 if(!/^\/assets\/share\/cards\/[a-z0-9]+(?:-[a-z0-9]+)*\.png$/.test(page.cover))throw Error('Choose a public ParseCove cover.');
 const slug=new URL(data.url).pathname.split('/').filter(Boolean).join('-');
 const title=line(data.title),description=line(data.text);
 const text=format==='markdown'
  ?`# ${markdownText(title)}\n\n${markdownText(description)}\n\n## Page link\n\n[${markdownText(title)}](${data.url})\n\n## Source\n\nParseCove. ${markdownText(title)}. ${data.url}\n\nPublic page summary. Tool inputs and results are not included.\n`
  :`${title}\n\n${description}\n\nPage link: ${data.url}\n\nSource reference:\n${citationPayload(page,'text')}\n\nPublic page summary. Tool inputs and results are not included.\n`;
 const extension=format==='markdown'?'md':'txt';
 return {text,filename:`parsecove-${slug}-page.${extension}`,mime:(format==='markdown'?'text/markdown':'text/plain')+';charset=utf-8',coverPath:page.cover,coverFilename:`parsecove-${slug}-public-cover.png`};
}
