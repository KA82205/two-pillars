"""Builds docs/index.html from site.html, and docs/data.json, from the record and the latest reading (model.py)."""
import html, json, os, re
import model as M

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(HERE, 'docs')


def fields(rows, now):
    """Every figure and sentence the page's own text uses, by the name it has in site.html."""
    r = M.record(rows); of = lambda k: f'{r[k][0]} of {r[k][1]}'; est = now['estimates']
    out = {k: of(k) for k in ('new', 'old', 'all', 'vote_new', 'vote_all', 'stood_new', 'broke_new', 'stood_old', 'broke_old', 'stood', 'broke', 'stood_vote', 'open')}
    out.update(first=r['first'], new_right=r['new'][0], new_n=r['new'][1], splits=r['split'][1], jumps=r['jumped'][1], year=now['year'],
               headline=now['headline'], text=now['text'], party_answer=now['answer_party'], jobs_answer=now['answer_jobs'], date=now['date_words'],
               chance_note=now['chance_note'], chance_words=now['chance_words'], jump=now['jump_words'], jump_at=f"{min(1, max(0, now['jump'] / 0.6)) * 100:.1f}",
               both_words=now['both_words'], broke_words=now['broke_words'], sign=('lean ' if now['kind'] == 'lean' else '') + (now['call'] if now['kind'] != 'even' else 'even'),
               party=M.NAME[now['party']], rival=M.NAME[M.OTHER[now['party']]])
    for k, e in est.items():
        d = 50 + (e['margin'] if e['party'] == 'D' else -e['margin']) / 2; votes = e['votes'] if e['party'] == 'D' else e['other']
        out.update({f'{k}_who': M.NAME[e['party']], f'{k}_by': M.points(e['margin']), f'{k}_side': e['party'], f'{k}_d': f'{d:.1f}', f'{k}_d0': f'{d:.0f}', f'{k}_r0': f'{100 - round(d):.0f}',
                    f'{k}_ev_d': votes, f'{k}_ev_r': 538 - votes, f'{k}_ev_w': f'{100 * votes / 538:.1f}', f'{k}_votes': e['votes']})
    return {k: str(v) for k, v in out.items()}


def build(rows, now, docs=DOCS, template=os.path.join(HERE, 'site.html')):
    r = M.record(rows)
    data = {'now': now, 'record': {k: r[k] for k in ('stood', 'broke', 'first')},
            'elections': [[e['year'], e['party'], int(e['united']), int(e['steady']), int(e['won']), e['nominee'], e['opponent'], e['jump'], e['why'], e['note'], int(M.held(e) == (e['vote'] > 0))] for e in rows]}
    with open(template, encoding='utf-8') as f: text = f.read()
    known = fields(rows, now)
    known_html = {k: html.escape(v, quote=True) for k, v in known.items()}
    text = re.sub(r'\{\{(\w+)\}\}', lambda m: known_html[m.group(1)] if m.group(1) != 'data' else json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c'), text)
    os.makedirs(docs, exist_ok=True)
    for name, body in (('index.html', text), ('data.json', json.dumps(now, ensure_ascii=False, indent=1) + '\n')):
        with open(os.path.join(docs, name + '.new'), 'w', encoding='utf-8') as f: f.write(body)
        os.replace(os.path.join(docs, name + '.new'), os.path.join(docs, name))
    return text
