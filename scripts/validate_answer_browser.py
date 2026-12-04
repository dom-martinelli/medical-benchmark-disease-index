"""Check the published comparison packets, model denominators, and protected test text."""
import argparse
import base64
import gzip
import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path

import pandas as pd

from index_leaderboards import read_catalog

ROOT = Path(__file__).resolve().parents[1]
CALL = re.compile(rb'window\.medicalAnswerPacket\("([\w-]+)","([A-Za-z0-9+/=]+)"\);\s*')


def load(folder,key):
    match=CALL.fullmatch((folder/(key+'.js')).read_bytes())
    assert match and match[1].decode()==key, key
    raw=gzip.decompress(base64.b64decode(match[2],validate=True))
    assert key.endswith(hashlib.sha256(raw).hexdigest()[:14]),key
    return json.loads(raw)


def catalog(folder):
    name=json.loads((folder/'manifest.js').read_text().split('(',1)[1].split(')',1)[0])
    return load(folder,name)


def run(public,local=None):
    cat=catalog(public)
    assert cat['edition']=='public'
    other={b['id']:b for b in catalog(local)['boards']} if local else {}
    standalone=json.loads((ROOT/'docs/demo/data/explorer.json').read_text())
    if 'item_shards' in standalone:
        standalone['items']=[i for name in standalone['item_shards'] for i in json.loads(gzip.decompress((ROOT/'docs/demo/data'/name).read_bytes()))]
    states={i['id'] for i in standalone['items'] if i['ev']=='item_level_results'}
    stored=pd.read_parquet(ROOT/'data/explorer_evaluations.parquet',columns=['item_id','score','run_id','metric_name'])
    assert not stored.duplicated(['run_id','item_id','metric_name']).any()
    candidates = pd.read_parquet(ROOT/'data/explorer_items.parquet').set_index('item_id')
    included = set(candidates.index[candidates.selection_reason.eq('')])
    assert len(standalone['items']) == standalone['denominators']['n_indexed'] == len(included)
    assert {item['id'] for item in standalone['items']} == included
    assert set(stored.dropna(subset='score').item_id) & included == states == set(cat['scored'])
    coded = pd.read_parquet(ROOT/'data/explorer_coded.parquet')
    fields = ['condition_name','role','no_condition_category','code','ccsr_description','icd_chapter',
              'code_system','code_provenance','label_provenance','label_scope','source_stage']
    rows_by_item = {}
    for iid, *row in coded[['item_id', *fields]].itertuples(index=False, name=None):
        rows_by_item.setdefault(iid, []).append(row)
    for item in standalone['items']:
        assert item['r'] == rows_by_item.get(item['id'], []) and 'label_source' not in item
    assert standalone['denominators']['n_scored']==len(states)
    links = pd.read_parquet(ROOT/'data/benchmark_crosswalk_v2.parquet')
    native_ids = dict(zip(links[['source','benchmark','item_id']].itertuples(index=False,name=None),links.index_item_id))
    policy, entries = read_catalog()
    prompts = candidates.question.to_dict()
    excluded = set(policy.index[policy.indexed_item_count.eq('0')])
    comparison_only = set(candidates.loc[candidates.selection_reason.eq('not_closed_ended'), 'source'])
    assert comparison_only <= excluded
    assert set(standalone['options']['sources']).isdisjoint(excluded)
    assert all(excluded.isdisjoint(x['bm']) and x['s'] not in excluded for x in standalone['items'])
    assert len(cat['boards']) == 323 and {(b['source'], b['benchmark']) for b in cat['boards']} == set(entries)
    if local:
        assert set(other) == {b['id'] for b in cat['boards']}
    retained_boards = Counter()
    tally=Counter()
    forbidden=re.compile(r'(?:[?&](?:token|access_token|api_key)=|gh[pousr]_[A-Za-z0-9]{30,}|hf_[A-Za-z0-9]{25,})')
    for b in cat['boards']:
        data=load(public,b['packet']);rows=data['rows'];models=b['models']
        assert len(rows)==len(b['items'])==len(data['previews'])==len({r[0] for r in rows})
        assert len(set(b['items']))==len(rows) and all(m[1]<=10 for m in models)
        assert [m[1] for m in models]==sorted(m[1] for m in models)
        if local:
            dlocal=load(local,other[b['id']]['packet'])
            assert rows==dlocal['rows'] and models==other[b['id']]['models']
        labels=cat['registry']
        if any(labels.get(str(k),[None,[]])[1] for k in b['items']):tally['protocols_with_ICD']+=1
        spec = policy.loc[entries[b['source'],b['benchmark']]]
        if spec.name in comparison_only:
            assert rows and models and all(m[3] > 0 for m in models), b['id']
            assert all(labels[str(k)][:2] == ['', []] for k in b['items']), b['id']
            retained_boards[spec.name] += 1
        assert b['text_policy'] == spec.text_policy and b['url'].startswith('https://')
        if spec.text_exclusion_reason: assert not any(data['previews']) and b['url'].startswith('https://')
        questions=[0]*len(models);weights=[0]*len(models);sums=[0.]*len(models)
        seen=0
        for page_num,name in enumerate(data['pages']):
            page=load(public,name)
            if local:lpage=load(local,dlocal['pages'][page_num])
            assert all(u.startswith(('https://','http://')) and not forbidden.search(u) for u in page['u'])
            for offset,item in enumerate(page['items']):
                q,opt,ref,_,answers,*_=item;i=seen;seen+=1
                canonical = native_ids.get((b['source'],b['benchmark'],rows[i][0]),'')
                linked, tags, _ = labels.get(str(b['items'][i]), ['', [], ''])
                assert linked == (canonical if canonical in included else ''), b['id']
                if not linked:
                    assert not tags, b['id']
                assert bool(q) == bool(prompts.get(canonical)),b['id']
                if spec.text_exclusion_reason:
                    assert not canonical and not any((q, opt, ref)), b['id']
                if b['source'] == 'healthbench':
                    assert q and q == prompts[canonical] and not opt and not ref, b['id']
                    assert data['previews'][i] == ' '.join(q.split())[:140]
                if not q:assert not any([q,opt,ref,data['previews'][i]]),b['id']
                tally['protocol_question_positions']+=1;tally['positions_with_public_prompt']+=bool(q)
                if local:
                    assert item[:3] == lpage['items'][offset][:3],b['id']
                    assert data['previews'][i] == dlocal['previews'][i]
                    other_answers=lpage['items'][offset][4]
                    assert set(answers)==set(other_answers)
                    tally['positions_with_local_prompt']+=bool(lpage['items'][offset][0])
                for j in range(len(models)):
                    key=str(j);attempts=answers.get(key,[])
                    if local:
                        counterpart=other_answers.get(key,[])
                        assert [(x[0],x[3],x[6]) for x in attempts]==[(x[0],x[3],x[6]) for x in counterpart]
                    if b['source']=='healthbench':assert all(x[1] is None and x[2] is None for x in attempts)
                    if b['benchmark'].lower()=='medbullets':assert all(len(str(x[k] or ''))<=12 for x in attempts for k in (1,2))
                    grades=[a[3] for a in attempts if a[3] is not None]
                    target=rows[i][2][j]
                    assert (target is None)==(not grades)
                    if grades:assert math.isclose(sum(grades)/len(grades),target,abs_tol=1e-11),(b['id'],rows[i][0],j)
                    if b['unit']=='preference':assert len(grades)==rows[i][3][j]
                    if grades and (rows[i][1] or b['unit']=='preference'):
                        weight=len(grades) if b['unit']=='preference' else 1
                        sums[j]+=weight*target;weights[j]+=weight;questions[j]+=1
                    tally['attempt_records']+=len(attempts)
                    tally['public_answer_or_choice']+=sum(bool(x[1] or x[2]) for x in attempts)
                    if local:tally['local_recorded_answers']+=sum(bool(x[1]) for x in counterpart)
        assert seen==len(rows)
        for j,m in enumerate(models):
            assert weights[j]==m[3] and math.isclose(sums[j]/weights[j],m[2],abs_tol=1e-10),(b['id'],m[0])
        tally['boards']+=1;tally['ranked_entries']+=len(models)
    assert set(retained_boards) == comparison_only
    print("Comparison leaderboards for free-text sources:", dict(retained_boards))
    print(json.dumps(dict(tally),indent=2))
    print(f"{stored.item_id.isin(included).sum():,} linked model-item scores on {len(states):,} distinct index items.")


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--local',type=Path,help='also verify score and attempt identity against the full local comparison packets')
    args=parser.parse_args()
    run(ROOT/'docs/demo/compare-data',args.local)
