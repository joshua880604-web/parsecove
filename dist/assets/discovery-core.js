function normalized(value){return String(value).normalize('NFKC').toLowerCase().replace(/(?:->|<-|[↔→←⇄↦\-_\/])/g,' ');}
export function matchesSearch(text,query){
 const haystack=normalized(text),terms=normalized(query).trim().split(/\s+/).filter(Boolean);
 return terms.every(term=>haystack.includes(term));
}
