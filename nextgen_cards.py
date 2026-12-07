"""Shared exact-plan disclosure copy, derived from the reviewed browser asset."""
import json,re
from pathlib import Path
from html import escape

SOURCE=Path(__file__).resolve().parent/'assets/nextgen-cards.js'
COPY=json.loads(re.search(r'^ const COPY = (\{.*\});$',SOURCE.read_text(encoding='utf-8'),re.M).group(1))
def card_markup(plan):
    key=re.sub(r'\s+next\s*gen®?$','',str(plan or '').strip().lower(),flags=re.I)
    row=COPY.get(key)
    if not row:return ''
    return '<details class="jm-nextgen-card"><summary>'+escape(row['title'])+'</summary><p>'+escape(row['description'])+'</p></details>'
def install_script(html):
    if 'id="jm-nextgen-card-copy"' in html:return html
    assert html.count('</head>')==1,'Missing or duplicate head closing tag'
    return html.replace('</head>','<script id="jm-nextgen-card-copy">'+SOURCE.read_text(encoding='utf-8')+'</script></head>',1)
