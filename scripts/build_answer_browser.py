"""Package recorded top-ten attempts for the public disease index and the full local reader."""
from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import json
import io
import math
import re
import unicodedata
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
PAGE = 64
# These releases explicitly license the case/QA and model-output data. Additional
# exam banks and restricted cases retain numeric results and source links online.
PUBLIC_TEXT = {
    "mmlu_pro": ("MIT (questions); Apache-2.0 (evaluation release)", "https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro"),
    "helm_mmlu": ("MIT (MMLU questions); HELM public runs", "https://huggingface.co/datasets/cais/mmlu"),
    "perumedqa": ("Apache-2.0 (v1 evaluation repository)", "https://github.com/rodrigo-carrillo/PeruMedQA/blob/main/LICENSE"),
    "csedb": ("Apache-2.0", "https://github.com/Medlinker-MG/CSEDB/blob/main/LICENSE"),
    "epikg": ("CC BY 4.0", "https://huggingface.co/datasets/alexstinard/epikg-clinicalbench"),
    "hivmedqa": ("CC BY 4.0", "https://zenodo.org/records/15868085"),
    "real_pocqi": ("CC BY 4.0", "https://huggingface.co/datasets/jjfenglab/Real-POCQi"),
    "medrank": ("CC BY-NC 4.0", "https://huggingface.co/datasets/medrank-benchmark/medrank-decisiongrade"),
}
INDEXED_OUTPUTS = {"medicalagentsbench", "helm_mmlu", "medhelm"}
AFRIMED_LICENSE = ("AfriMed-QA team, 2024 · CC BY-NC-SA 4.0 (public evaluation files)",
                   "https://github.com/intron-innovation/AfriMed-QA/blob/9bb0ffc03ef41a0568c3f47223a23997922afb52/LICENSE")
EMAIL = re.compile(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
TOKEN = re.compile(r"(?:[A-Ja-j][.)]?|[0-9]{1,3}(?:\.[0-9]+)?|yes|no|maybe|true|false)", re.I)
DIAGNOSIS = re.compile(
    r"(?:what is (?:the |this (?:patient.s|child.s) )?(?:most (?:likely|probable) |likely |probable )?diagnosis"
    r"|which (?:of the following (?:conditions|disorders|diseases|diagnoses) )?(?:is|would be) (?:the )?(?:most (?:likely|probable) )?diagnosis"
    r"|which (?:of the following )?diagnos(?:is|es) is most (?:likely|probable))\s*[?:.]?\s*$", re.I)
KOREAN_REVISION = "79efd6f91edfc8036330d7a4daa88b9f2deb9a82"
KOREAN_TEST_FILES = [
    "dentist/test-00000-of-00001-645f5ab026926718.parquet",
    "doctor/test-00000-of-00001-a16785256f5f42b8.parquet",
    "nurse/test-00000-of-00001-6cedd51593e66a5b.parquet",
    "pharm/test-00000-of-00001-6c8906f734645a70.parquet"
]


def korean_questions(bank, folder):
    """Reproduce the evaluator's profession + test-row ID; require every recorded answer key to agree."""
    cache = folder / ("question-bank-" + KOREAN_REVISION[:12] + ".parquet")
    if cache.exists():
        questions=pd.read_parquet(cache)
    else:
        rows=[]
        for path in KOREAN_TEST_FILES:
            subset=path.split("/",1)[0]
            url=f"https://huggingface.co/datasets/sean0042/KorMedMCQA/resolve/{KOREAN_REVISION}/{path}"
            reply=requests.get(url,timeout=(10,60));reply.raise_for_status()
            native=pd.read_parquet(io.BytesIO(reply.content))
            for i,r in enumerate(native.itertuples()):
                rows.append((f"{subset}_{i}",chr(64+int(r.answer)),r.question,
                             json.dumps({k:getattr(r,k) for k in 'ABCDE'},ensure_ascii=False),url))
        questions=pd.DataFrame(rows,columns=['item_id','reference','question','options','item_source_url'])
    local=bank.set_index('item_id'); verified=questions.set_index('item_id').reindex(local.index)
    if verified.question.isna().any() or not local.reference.eq(verified.reference).all():
        raise ValueError("KorMedMCQA native IDs or test answer keys disagree with the evaluation")
    local[['question','options','item_source_url']]=verified[['question','options','item_source_url']]
    if not cache.exists():
        tmp=cache.with_suffix('.tmp');questions.to_parquet(tmp,index=False);tmp.replace(cache)
    return local.reset_index()



def clean(x):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return None
    return x


def public_text(value):
    return EMAIL.sub("[EMAIL]", value) if isinstance(value, str) and "@" in value else value


def unpack(x):
    x = clean(x)
    if not isinstance(x, str):
        return x
    if x[:1] in ('[', '{', '"'):
        try:
            return json.loads(x)
        except ValueError:
            pass
    return x


def textkey(value):
    return ' '.join(unicodedata.normalize('NFKC', str(value)).casefold().strip(' .\t\n').split())


def reference_text(reference, options):
    value = unpack(reference)
    if isinstance(value, list):
        value = value[0] if len(value) == 1 else None
    if isinstance(value, dict) or not value:
        return None
    choices = unpack(options)
    if isinstance(choices, dict):
        value = {str(k).casefold(): v for k, v in choices.items()}.get(str(value).casefold(), value)
    elif isinstance(choices, list) and re.fullmatch(r'[A-Ja-j]', str(value)):
        i = ord(str(value).upper()) - 65
        if i < len(choices):
            value = choices[i]
    return value if isinstance(value, str) else None


def official_descriptions(data):
    archive = data/'reference'/'icd10cm-April-1-2026.zip'
    if not archive.exists():
        raise FileNotFoundError('The pinned CMS ICD-10-CM order file is required for exact diagnosis matches.')
    descriptions = {}
    with zipfile.ZipFile(archive) as z:
        file = next(n for n in z.namelist() if 'order' in n.lower() and n.lower().endswith('.txt'))
        for line in z.read(file).decode('utf-8-sig', 'replace').splitlines():
            raw = line[6:13].strip()
            if raw and len(line) > 77:
                code = raw[:3] + ('.' + raw[3:] if len(raw) > 3 else '')
                descriptions[code] = line[77:].strip()
    return descriptions


def official_names(descriptions, coded):
    by_name = defaultdict(set)
    for code, description in descriptions.items():
        by_name[textkey(description)].add(code)
    meta = {r.code: (r.icd_chapter,r.ccsr_description) for r in coded.itertuples()
            if r.code_system == 'ICD-10-CM' and r.code != 'unmatched'}
    # Require chapter/CCSR metadata from this same release of the local index.
    return {name: (next(iter(codes)), *meta[next(iter(codes))]) for name,codes in by_name.items()
            if len(codes)==1 and next(iter(codes)) in meta}


def packet(folder, prefix, obj):
    raw = json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode()
    name = prefix + '-' + hashlib.sha256(raw).hexdigest()[:14]
    path = folder / (name + '.js')
    if not path.exists():
        packed = gzip.compress(raw, compresslevel=3, mtime=0)
        temp = path.with_suffix('.tmp')
        temp.write_bytes(b'window.medicalAnswerPacket("' + name.encode() + b'","' + base64.b64encode(packed) + b'");\n')
        temp.replace(path)
    return name


def summary_packet(folder, edition, data):
    data = dict(data, edition=edition)
    key = packet(folder, 'catalog', data)
    temp=folder/'manifest.tmp'
    temp.write_text('window.medicalAnswerManifest(' + json.dumps(key) + ');\n')
    temp.replace(folder/'manifest.js')
    return key


def published_choice(response, prediction, options, source):
    choices = unpack(options)
    names = {str(v).strip():str(k) for k,v in choices.items()} if isinstance(choices,dict) else (
        {str(v).strip():chr(65+i) for i,v in enumerate(choices)} if isinstance(choices,list) and len(choices)<=26 else {})
    def safe(value):
        if not isinstance(value,str):
            return None
        candidate=value.strip()
        if TOKEN.fullmatch(candidate) or (source=='icpc2' and re.fullmatch(r'[A-Z]\d\d',candidate)):
            return candidate
        return names.get(candidate)
    return safe(response), safe(prediction)


def model_order(board, all_ranks):
    rows = all_ranks[all_ranks.figure_id.eq(board.figure_id) & all_ranks['rank'].le(10)].copy()
    rows['fold'] = rows.model.str.casefold()
    rows = rows.sort_values(['rank','fold','model'])
    return [[r.model,int(r.rank),float(r.figure_value),int(r.figure_n)] for r in rows.itertuples()]


def build(archive, local, public, classification_workspace=None):
    for folder in [local,public]:
        folder.mkdir(parents=True,exist_ok=True)
    data = ROOT/'data'
    from selection_flow import RULES, selection_reasons
    candidates = pd.read_parquet(data/'explorer_items.parquet').set_index('item_id')
    eligible = set(candidates.index[selection_reasons(candidates, pd.read_csv(RULES)).eq("")])
    index = candidates.to_dict('index')
    coded = pd.read_parquet(data/'explorer_coded.parquet')
    annotated = set(coded.item_id)
    descriptions = official_descriptions(data)
    names = official_names(descriptions,coded)
    extensions = {}
    if classification_workspace:
        from answer_classification import read_coded_workspace, question_id
        extensions = read_coded_workspace(classification_workspace, descriptions)
    inherited=defaultdict(list)
    for r in coded.itertuples():
        if r.code_system and r.code and r.code!='unmatched':
            inherited[r.item_id].append((r.code,r.condition_name,r.role,r.icd_chapter,r.ccsr_description,r.code_provenance))
    from index_leaderboards import CROSSWALK, read_catalog, tjh_prompts
    task_catalog, entries = read_catalog()
    link_df = pd.read_parquet(CROSSWALK)
    if link_df.duplicated(['source','benchmark','item_id']).any():
        raise ValueError('Duplicate native item in the crosswalk')
    if set(link_df.index_item_id) - set(index):
        raise ValueError('The native crosswalk refers to missing index items')
    index_links={(r.source,r.benchmark,r.item_id):r.index_item_id for r in link_df.itertuples()}
    boards=pd.read_csv(archive/'answer_backed_protocols.csv').sort_values(['source','benchmark','protocol'])
    ranks=pd.read_csv(archive/'leaderboards.csv')
    cohort_frame=pd.read_parquet(archive/'data'/'matched_items.parquet')
    cohorts={k:set(v.item_id) for k,v in cohort_frame.groupby(['source','benchmark','protocol'],sort=False)}
    labels={}; registry={}; next_q=0; catalogs={'local':[],'public':[]}; scored_ids=set()
    evaluation_frames=[]; used={local:set(),public:set()}; ext_count=0
    for src,definitions in boards.groupby('source',sort=True):
        folder=archive/'data'/src
        bank=pd.read_parquet(folder/'items.parquet')
        if src=='kormedmcqa':bank=korean_questions(bank,folder)
        if src=='medagentboard':bank=tjh_prompts(bank,None)
        bank=bank[bank.benchmark.isin(definitions.benchmark)].sort_values(['benchmark','item_id'])
        lookup={}
        for r in bank.itertuples():
            qi=next_q;next_q+=1
            canonical=index_links.get((src,r.benchmark,r.item_id),'')
            tags=unpack(r.tags) or {}
            specialty=tags.get('specialty','') if src in ('real_pocqi','afrimedqa') and isinstance(tags,dict) else ''
            if isinstance(specialty,str):
                specialty=specialty.strip().replace('_',' ')
                if specialty.casefold() in ('nan','n/a','unknown','none','not specified'):
                    specialty=''
            if src=='perumedqa' and isinstance(tags,dict):
                exam=unicodedata.normalize('NFC',str(tags.get('exam_file','')))
                if exam and not exam.startswith('Prueba '):specialty=exam
            tags_for_item=list(inherited.get(canonical,())) if canonical in eligible else []
            if canonical in eligible and canonical not in annotated and canonical.startswith('recorded-') and isinstance(r.question,str) and DIAGNOSIS.search(r.question[-230:]) and clean(r.options):
                target=reference_text(r.reference,r.options)
                native=names.get(textkey(target)) if target else None
                if native:
                    code,chapter,category=native
                    tags_for_item.append((code,target,'tested',chapter,category,'Diagnosis question and keyed answer exactly match a CMS ICD-10-CM description'))
                    ext_count+=1
            extension = extensions.get((src, r.benchmark, r.item_id))
            if extension and canonical in eligible and canonical not in annotated and not tags_for_item:
                expected_id, extra_tags = extension
                if question_id(r.question, r.options, r.reference) != expected_id:
                    raise ValueError(f"Archived classifier input changed for {src}/{r.benchmark}/{r.item_id}")
                tags_for_item.extend(extra_tags)
            label_ids=[labels.setdefault(tuple(str(x) for x in lab),len(labels)) for lab in tags_for_item]
            if canonical or label_ids or specialty:
                registry[qi]=[canonical if canonical in eligible else '',label_ids,specialty]
            lookup[(r.benchmark,r.item_id)]=(qi,r,canonical)
        ds=pd.read_parquet(folder/'responses.parquet')
        grouped=ds.groupby(['benchmark','protocol'],sort=False)
        for b in definitions.itertuples():
            frame=grouped.get_group((b.benchmark,b.protocol))
            license_info=PUBLIC_TEXT.get(src)
            if src=='afrimedqa' and b.benchmark.startswith('AfriMed-QA'):
                license_info=AFRIMED_LICENSE
            task = task_catalog.loc[entries[src,b.benchmark]]
            models=model_order(b,ranks); model_ids={m[0]:i for i,m in enumerate(models)}
            reference=cohorts.get((src,b.benchmark,b.protocol),set())
            ids=sorted(set(frame.item_id),key=lambda i:(i not in reference,i))
            loc={item:j for j,item in enumerate(ids)}
            matrix=np.full((len(ids),len(models)),np.nan)
            counts=np.zeros(matrix.shape,dtype=int)
            selected=frame[frame.model.isin(model_ids)].copy()
            grouped_scores=selected.groupby(['item_id','model'],sort=False).score.agg(['mean','count']).reset_index()
            row=grouped_scores.item_id.map(loc).to_numpy();col=grouped_scores.model.map(model_ids).to_numpy()
            matrix[row,col]=grouped_scores['mean'];counts[row,col]=grouped_scores['count']
            mask=np.array([i in reference for i in ids],dtype=bool)
            pair=b.unit=='preference'
            for j,m in enumerate(models):
                n=int(counts[:,j].sum()) if pair else int(mask.sum())
                value=(np.nansum(matrix[:,j]*counts[:,j])/n if pair else np.mean(matrix[mask,j]))
                if n!=m[3] or not math.isclose(value,m[2],abs_tol=1e-10):
                    raise ValueError(f'Aggregate reconciliation failed for {b.figure_id}/{m[0]}')
            indexed={i: lookup[b.benchmark,i][2] for i in ids if lookup[b.benchmark,i][2]}
            scored_frame = frame[frame.score.notna() & frame.item_id.isin(indexed)]
            evidence = scored_frame.groupby(['item_id','model'],sort=False).score.agg(['mean','count']).reset_index()
            if len(evidence):
                evidence=evidence.rename(columns={'item_id':'native_item_id','model':'model_id','mean':'score','count':'n_scored_attempts'})
                evidence['item_id']=evidence.native_item_id.map(indexed);scored_ids.update(evidence.item_id)
                evidence['figure_id']=b.figure_id;evidence['benchmark_id']=entries[src,b.benchmark];evidence['archive_benchmark']=b.benchmark;evidence['release_id']=src;evidence['metric_name']=b.metric
                evidence['run_id']=b.figure_id+'/'+evidence.model_id
                evidence['model_version']=None
                provenance=scored_frame.drop_duplicates(['item_id','model'])[['item_id','model','source_url','source_locator']].rename(columns={'item_id':'native_item_id','model':'model_id'})
                evidence=evidence.merge(provenance,on=['native_item_id','model_id'],validate='one_to_one')
                evidence['scorer']=b.method;evidence['result_provenance']=b.source_label
                evidence['availability_state']='item_level_results';evidence['evaluation_date']=None
                evidence['correct']=pd.array([None]*len(evidence),dtype='boolean')
                if any(word in b.metric.lower() for word in ('accuracy','exact match','correctness')):
                    binary=evidence.score.isin([0.,1.])
                    evidence.loc[binary,'correct']=evidence.loc[binary,'score'].eq(1).astype('boolean')
                evidence['in_shared_cohort']=evidence.native_item_id.isin(reference)
                evaluation_frames.append(evidence)
            per_item=defaultdict(list)
            for r in selected.itertuples(index=False):
                per_item[r.item_id].append(r)
            qnums=[lookup[b.benchmark,i][0] for i in ids]
            detail_names={local:[],public:[]}
            previews={local:[],public:[]}
            for start in range(0,len(ids),PAGE):
                urls={}
                def uri(url):
                    if not isinstance(url,str) or not url.startswith(('https://','http://')):return None
                    return urls.setdefault(url,len(urls))
                local_items=[]; public_items=[]
                for iid in ids[start:start+PAGE]:
                    _,it,canon=lookup[b.benchmark,iid]
                    allowed = bool(canon and not task.text_exclusion_reason and index[canon]['question_redistribution_allowed'])
                    prompt_only = task.text_policy == 'prompt only'
                    public_q = (index[canon]['question'] if prompt_only else public_text(clean(it.question))) if allowed else None
                    for destination in (local,public):
                        previews[destination].append(' '.join((public_q or '').split())[:140])
                    public_opt = public_text(clean(it.options)) if allowed and not prompt_only else None
                    public_ref = public_text(clean(it.reference)) if allowed and not prompt_only else None
                    # Question licensing does not establish permission for model transcripts.
                    old_output_rights = bool(canon and not canon.startswith('recorded-') and src in INDEXED_OUTPUTS)
                    allow_output = allowed and (bool(license_info) or old_output_rights)
                    item_url=uri(it.item_source_url)
                    tags=unpack(it.tags) or {}
                    visual=(tags.get('image') or tags.get('image_path')) if isinstance(tags,dict) else None
                    def make_item(q,opt,ref):
                        return [q,opt,ref,item_url,{},str(visual).rsplit('/',1)[-1] if visual else None]
                    local_item=make_item(public_q,public_opt,public_ref)
                    public_item=make_item(public_q,public_opt,public_ref)
                    for r in per_item[iid]:
                        j=model_ids[r.model]; link=uri(r.source_url); raw=clean(r.response);pred=clean(r.prediction);value=clean(r.score)
                        st=r.answer_status
                        local_row=[r.attempt,raw,pred,value,st,link,r.source_locator]
                        if allow_output:
                            public_row=[r.attempt,public_text(raw),public_text(pred),value,st,link,r.source_locator]
                        else:
                            ans,parsed=published_choice(raw,pred,it.options,src) if src!='healthbench' else (None,None)
                            public_row=[r.attempt,ans,parsed,value,
                                        'source_only' if st=='available' and not ans else 'choice_only' if ans and ans!=raw else st,link,r.source_locator]
                        local_item[4].setdefault(j,[]).append(local_row if allowed and not prompt_only else public_row)
                        public_item[4].setdefault(j,[]).append(public_row)
                    local_items.append(local_item);public_items.append(public_item)
                url_list=list(urls)
                for out,items in [(public,public_items),(local,local_items)]:
                    name=packet(out,'a',{'u':url_list,'items':items});detail_names[out].append(name);used[out].add(name)
            stats=[[iid,int(mask[i]),[None if not np.isfinite(v) else float(v) for v in matrix[i]],
                    counts[i].tolist() if pair else None] for i,iid in enumerate(ids)]
            for edition,out in [('local',local),('public',public)]:
                name=packet(out,'b',{'rows':stats,'pages':detail_names[out],'pageSize':PAGE,'previews':previews[out]});used[out].add(name)
                lic=(task.license,task.license_url)
                catalogs[edition].append(dict(id=b.figure_id,source=src,release=b.source_label,benchmark=b.benchmark,
                    protocol=b.protocol,metric=b.metric,unit=b.unit,scale=b.scale_max,higher=bool(b.higher_is_better),
                    method=b.method,url=b.homepage,models=models,items=qnums,packet=name,license=lic,
                    text_policy=task.text_policy,
                    ranked=int(ranks.figure_id.eq(b.figure_id)[ranks['rank'].notna()].sum())))
        print(f'{src}: {len(definitions)} leaderboards',flush=True)
    evaluations=pd.concat(evaluation_frames,ignore_index=True)
    if evaluations.duplicated(['run_id','item_id','metric_name']).any():raise ValueError('Duplicate scored evaluation')
    output=data/'explorer_evaluations.parquet'
    if not output.exists() or not pd.read_parquet(output).equals(evaluations.reset_index(drop=True)):
        evaluations.to_parquet(output.with_suffix('.tmp'),index=False,compression='zstd')
        output.with_suffix('.tmp').replace(output)
    for edition,out in [('local',local),('public',public)]:
        payload=dict(boards=catalogs[edition],labels=list(labels),registry=registry,scored=sorted(scored_ids & eligible),date='2026-12-03')
        name=summary_packet(out,edition,payload);used[out].add(name)
        for old in out.glob('*.js'):
            if old.name!='manifest.js' and re.fullmatch(r'(?:a|b|catalog)-[0-9a-f]{14}',old.stem) and old.stem not in used[out]:
                old.unlink()
    print(f'{len(boards)} boards, {len(evaluations):,} linked model-item results, {len(scored_ids & eligible):,} selected index items with scores, {ext_count:,} native question IDs with additional exact diagnosis labels.')
    print(f'{sum(bool(v[1]) for v in registry.values()):,} coded release-specific items.')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive',type=Path,required=True)
    parser.add_argument('--classification-workspace',type=Path,help='include completed, locally coded questions with verified native links')
    parser.add_argument('--local-output',type=Path,default=ROOT/'data'/'comparison_v2',help='Local comparison edition')
    args=parser.parse_args()
    build(args.archive,args.local_output,ROOT/'docs'/'demo'/'compare-data',args.classification_workspace)
