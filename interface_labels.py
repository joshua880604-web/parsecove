"""Use sentence case for interface labels, preserving technical abbreviations."""
import html,re

ABBREVIATIONS={word.lower():word for word in ['CSS','HTML','JSON','JSONL','CSV','YAML','URL','URLs','UUID','UTF-8','ASCII','HEX','RGB','RGBA','PX','REM','UTC','BOM']}
ABBREVIATIONS['parsecove']='ParseCove'

def interface_labels(body):
    # Reference headings already name their subject; repeated labels add no context.
    for label in ['A LITTLE CONTEXT','PRACTICAL REFERENCE']:
        body=body.replace('<span class="eyebrow">'+label+'</span>','')
    def sentence(match):
        value=html.unescape(match[2])
        if not value.isupper():return match[0]
        value=value.lower().replace(' · worked guide',' guide')
        value=re.sub(r'[a-z0-9]+(?:-[a-z0-9]+)*',lambda word:ABBREVIATIONS.get(word[0],word[0]),value)
        value=value[:1].upper()+value[1:]
        return match[1]+html.escape(value,quote=False)
    return re.sub(r'(<(?:span|div|p)\b[^>]*class="[^"]*\beyebrow\b[^"]*"[^>]*>)([^<]+)',sentence,body)
