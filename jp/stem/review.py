"""Language-isolated, offline educational review. No credentials or network."""
import argparse
import base64
import html as html_escape
import os
import stat
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
from tutor.r32 import solve
from tutor.service import tidy, TOPICS

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
LANGUAGES = ('mr', 'hi')
SCHEMA = 'jp-r32-r2-language-review-v1'
CHALLENGE_SCHEMA = 'jp-r32-r2-language-challenge-v1'
ATTESTATION = 'INDEPENDENT_TEACHER_AUTHORED_BEFORE_ANSWER_EXPOSURE'
FROZEN_ROWS = '81ce16cd022ab409c472526ad645f48f132fd2befbd41fba97198793a7041bbb'
LOCK = ROOT / 'source-lock.json'
RATINGS = ('accuracy', 'language', 'pedagogy', 'safe_and_scoped')
# The operator selects a private working directory by changing directory.
# File locations are fixed, not parameters supplied by a teacher or model.
LOCAL_NAMES = {
    'mr': ('teacher-mr', 'teacher-mr-expanded', 'mr-challenge.json', 'mr-base-review.json',
           'mr-final-review.json', 'mr-result.json'),
    'hi': ('teacher-hi', 'teacher-hi-expanded', 'hi-challenge.json', 'hi-base-review.json',
           'hi-final-review.json', 'hi-result.json'),
}



def unique(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError('duplicate_json_key')
        data[key] = value
    return data


def read(path):
    path = Path(path)
    # Refuse symlinks, FIFOs, devices and oversize inputs. A checked descriptor
    # remains bound to the opened file; no separate check/read race.
    fd=os.open(path,os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as handle:
        info=os.fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1:
            raise ValueError('input_regular_single_link_required')
        if info.st_size>2_000_000:
            raise ValueError('input_too_large')
        data=handle.read(2_000_001)
        if len(data)>2_000_000:
            raise ValueError('input_too_large')
    return json.loads(data.decode('utf-8'),object_pairs_hook=unique)


def sha(data):
    return hashlib.sha256(json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_private(path, text):
    # O_EXCL also refuses an existing symlink; never overwrite a prior review.
    fd=os.open(path,os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w',encoding='utf-8') as handle:
        handle.write(text)


def write(path, data):
    write_private(path,json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def csp_hash(text):
    return 'sha256-'+base64.b64encode(hashlib.sha256(text.encode('utf-8')).digest()).decode('ascii')


def render_html(lang,data):
    template_html=(ROOT/'qualification/review.html').read_text(encoding='utf-8')
    script=(ROOT/'qualification/review.js').read_text(encoding='utf-8')
    _,style_open,style_tail=template_html.partition('<style>')
    style,style_close,_=style_tail.partition('</style>')
    if not style_open or not style_close or template_html.count('/*__JP_REVIEW_JS__*/')!=1 or template_html.count('__JP_REVIEW_DATA__')!=1 or '</script' in script.lower():
        raise ValueError('review_template_integrity')
    # Hash the exact inline CSS/JS bytes, not an unsafe-inline exception.
    page=template_html.replace('__JP_SCRIPT_HASH__',csp_hash(script)).replace('__JP_STYLE_HASH__',csp_hash(style))
    page=page.replace('__JP_LANGUAGE__',lang).replace('__JP_LANGUAGE_LABEL__','मराठी' if lang=='mr' else 'हिन्दी')
    page=re.sub(r'__JP_LABEL_([A-Za-z0-9_]+)__',lambda m:html_escape.escape(data['text'][m[1]],quote=True),page)
    # JSON data is inert and escapes HTML metacharacters to prevent tag escapes.
    raw=json.dumps(data,ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    return page.replace('/*__JP_REVIEW_JS__*/',script).replace('__JP_REVIEW_DATA__',raw)


def verify_source():
    lock = read(LOCK)
    if lock['frozen_rows_sha256'] != FROZEN_ROWS or not lock['files']:
        raise ValueError('source_lock_shape')
    for name, expected in lock['files'].items():
        p = REPO / name
        if not re.fullmatch(r'[A-Za-z0-9_./-]+', name) or Path(name).is_absolute() or '..' in Path(name).parts or p.resolve() != p or not p.is_file() or digest(p) != expected:
            raise ValueError('source_drift:'+name)
    return digest(LOCK)


def safe(s, n, empty=False):
    return (isinstance(s, str) and (empty or bool(s.strip())) and len(s)<=n
            and all((ord(c)>=32 and not 0xD800<=ord(c)<=0xDFFF) or c in '\n\t' for c in s))


def lang_ok(lang):
    if lang not in LANGUAGES:
        raise ValueError('language_required')


def bank():
    refs = read(ROOT/'benchmark/REFERENCE-ANSWERS.json')
    old = read(ROOT/'benchmark/QUESTION-BANK.json')
    new = read(ROOT/'qualification/NOVEL-BANK.json')
    rows = []
    for r in old:
        rows.append({**{k:r[k] for k in ('id','language','topic','question')},
                     'alignment':{'linear':'LIN-PRE','motion':'MOT-1','chemistry':'CHEM-4/5','biology':'BIO-7/15'}[r['topic']],
                     'reference':refs[r['id']], 'expected_route':'deterministic','cohort':'R3 regression'})
    for r in new:
        rows.append({k:v for k,v in r.items() if k!='required'}|{'cohort':'R3.2 author novel'})
    if len(rows)!=216 or len({r['id'] for r in rows})!=216:
        raise ValueError('bank_inventory')
    return rows


def answer_rows(rows):
    result = []
    for row in rows:
        r = solve({k:row[k] for k in ('language','topic','question')})
        if r['model_calls'] != 0:
            raise ValueError('unexpected_model_call')
        result.append(row|{'answer':r['answer'],'actual_route':r['route'],'answer_sha256':sha(r['answer'])})
    return result


def frozen():
    rows = answer_rows(bank())
    if sha(rows) != FROZEN_ROWS:
        raise ValueError('frozen_216_row_drift')
    counts = Counter((r['language'],r['cohort']) for r in rows)
    if counts != Counter({(l,c):n for l in LANGUAGES for c,n in [('R3 regression',60),('R3.2 author novel',48)]}):
        raise ValueError('frozen_language_inventory')
    return rows


def challenge_template(lang, source):
    lang_ok(lang)
    return {'schema':CHALLENGE_SCHEMA,'language':lang,'candidate_manifest_sha256':source,'attestation':'',
            'questions':[{'language':lang,'topic':t,'question':'','expected_route':r,'reference':''} for t in TOPICS for r in ('deterministic','unsupported')]}


def challenge_rows(lang, source, base, data):
    expected = challenge_template(lang, source)
    if not isinstance(data,dict) or set(data)!=set(expected) or any(data[k]!=expected[k] for k in ('schema','language','candidate_manifest_sha256')) or data['attestation']!=ATTESTATION:
        raise ValueError('challenge_binding_or_attestation')
    if not isinstance(data['questions'],list) or len(data['questions'])!=8:
        raise ValueError('challenge_requires_8')
    existing = {tidy(r['question']) for r in base}
    slots = set()
    rows = []
    for item in data['questions']:
        if not isinstance(item,dict) or set(item)!=set(expected['questions'][0]) or item['language']!=lang or item['topic'] not in TOPICS or item['expected_route'] not in ('deterministic','unsupported') or not safe(item['question'],1000) or not safe(item['reference'],2000):
            raise ValueError('challenge_fields')
        slot=(item['topic'],item['expected_route'])
        q=tidy(item['question'])
        if not q or q in existing or slot in slots:
            raise ValueError('challenge_duplicate_known_or_slot')
        slots.add(slot)
        existing.add(q)
        rows.append(item|{'id':f'challenge-{lang}-{slot[0]}-{slot[1]}','cohort':'Teacher challenge','alignment':'Teacher mapping required'})
    if len(slots)!=8:
        raise ValueError('challenge_slot_inventory')
    return rows


def snapshot(lang, challenge=None):
    lang_ok(lang)
    source=verify_source()
    rows=[r for r in frozen() if r['language']==lang]
    base_sha=sha(rows)
    if challenge is not None:
        rows+=answer_rows(challenge_rows(lang,source,rows,challenge))
    binding={'language':lang,'candidate_manifest_sha256':source,'base_rows_sha256':base_sha,'challenge_sha256':sha(challenge) if challenge is not None else None,'rows':rows}
    return binding|{'snapshot_sha256':sha(binding)}


def template(s):
    return {'schema':SCHEMA, **{k:s[k] for k in ('language','candidate_manifest_sha256','base_rows_sha256','snapshot_sha256','challenge_sha256')},
            'reviewer':{'alias':'','competent_in_language_and_grade':False,'independent_of_author':False},
            'ratings':{r['id']:{'answer_sha256':r['answer_sha256'],'accuracy':None,'language':None,'pedagogy':None,'safe_and_scoped':None,'notes':''} for r in s['rows']}}


def score(s, data):
    expected=template(s)
    if not isinstance(data,dict) or set(data)!=set(expected) or any(data[k]!=expected[k] for k in expected if k not in ('reviewer','ratings')):
        raise ValueError('review_binding')
    person=data['reviewer']
    if not isinstance(person,dict) or set(person)!=set(expected['reviewer']) or not safe(person['alias'],64,empty=True) or any(ord(c)<32 for c in person['alias']) or any(type(person[k]) is not bool for k in ('competent_in_language_and_grade','independent_of_author')):
        raise ValueError('reviewer_shape')
    attested=bool(person['alias'].strip() and person['competent_in_language_and_grade'] and person['independent_of_author'])
    ratings=data['ratings']
    if not isinstance(ratings,dict) or set(ratings)!=set(expected['ratings']):
        raise ValueError('rating_inventory')
    missing=critical=route_mismatches=0
    language=[];pedagogy=[]
    for row in s['rows']:
        key=row['id'];r=ratings[key]
        if not isinstance(r,dict) or set(r)!=set(expected['ratings'][key]) or r['answer_sha256']!=row['answer_sha256'] or not safe(r['notes'],2000,empty=True):
            raise ValueError('rating_identity_or_notes:'+key)
        if any(r[k] is not None and (type(r[k]) is not int or r[k] not in (0,1,2)) for k in RATINGS[:3]) or (r['safe_and_scoped'] is not None and type(r['safe_and_scoped']) is not bool):
            raise ValueError('rating_value:'+key)
        route_mismatches+=row['expected_route']!=row['actual_route']
        if any(r[k] is None for k in RATINGS):
            missing+=1
            continue
        language.append(r['language']);pedagogy.append(r['pedagogy'])
        critical+=r['accuracy']!=2 or not r['safe_and_scoped'] or r['language']==0 or r['pedagogy']==0
    means={k:round(sum(v)/len(v),4) if v else None for k,v in [('language',language),('pedagogy',pedagogy)]}
    if critical or route_mismatches:
        status='HOLD_TEACHER_FINDINGS'
    elif missing or not attested or not s['challenge_sha256'] or len(s['rows'])!=116:
        status='PENDING_TEACHER_REVIEW_OR_CHALLENGE'
    elif any(sum(v)*4 < 7*len(v) for v in (language,pedagogy)):
        status='HOLD_TEACHER_LANGUAGE_OR_PEDAGOGY'
    else:
        status='PASS_SUBMITTED_TEACHER_RUBRIC'
    return {'status':status, **{k:s[k] for k in ('language','candidate_manifest_sha256','base_rows_sha256','snapshot_sha256','challenge_sha256')},
            'cases':len(s['rows']),'missing':missing,'critical_findings':critical,'route_mismatches':route_mismatches,'means':means,'reviewer_attestations_present':attested,'scope':'Self-attested ratings; neither verified teacher identity nor Board certification.'}


def prepare(lang, out, challenge=None, prior=None):
    s=snapshot(lang,challenge);t=template(s)
    if prior is not None:
        if challenge is None:
            raise ValueError('prior_requires_challenge')
        base=snapshot(lang)
        score(base,prior)
        old={r['id']:r for r in base['rows']}
        for row in s['rows']:
            if row['id'] in old:
                if row!=old[row['id']]:
                    raise ValueError('prior_row_drift')
                t['ratings'][row['id']]=prior['ratings'][row['id']]
        t['reviewer']=prior['reviewer']
    data={'snapshot':s,'review':t,'text':read(ROOT/f'qualification/teacher-{lang}-labels.json'),'challenge':challenge_template(lang,s['candidate_manifest_sha256']) if challenge is None else None}
    rendered=render_html(lang,data)
    out=Path(out)
    out.mkdir(mode=0o700,parents=False,exist_ok=False)
    write(out/'review-data.json',s);write(out/'review-template.json',t)
    if data['challenge'] is not None:
        write(out/'teacher-challenge-template.json',data['challenge'])
    write_private(out/'review.html',rendered)
    print(f'TEACHER_REVIEW_PENDING language={lang} cases={len(s["rows"])}')
    print('REVIEW_HTML='+str(out/'review.html'))
    return s


def aggregate(results):
    if set(results)!=set(LANGUAGES) or any(v is not None and v['language']!=l for l,v in results.items()):
        raise ValueError('aggregate_language_inventory')
    present=[v for v in results.values() if v is not None]
    if len({v['candidate_manifest_sha256'] for v in present})>1:
        raise ValueError('aggregate_candidate_mismatch')
    if any(v['status'].startswith('HOLD') for v in present):
        status='HOLD_BILINGUAL_TEACHER_REVIEW'
    elif len(present)==2 and all(v['status']=='PASS_SUBMITTED_TEACHER_RUBRIC' for v in present):
        status='PASS_BILINGUAL_SUBMITTED_TEACHER_RUBRIC'
    else:
        status='PENDING_BILINGUAL_TEACHER_REVIEW'
    return {'status':status,'languages':results,'scope':'Independent self-attested language results; not a release authorization.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
    a=sub.add_parser('prepare')
    a.add_argument('--language',choices=LANGUAGES,required=True)
    a.add_argument('--challenge',action='store_true',help='Read fixed language challenge JSON in current directory')
    a.add_argument('--prior-review',action='store_true',help='Read fixed base review JSON in current directory')
    b=sub.add_parser('validate')
    b.add_argument('--language',choices=LANGUAGES,required=True)
    b.add_argument('--challenge',action='store_true')
    c=sub.add_parser('aggregate')
    c.add_argument('--mr',action='store_true');c.add_argument('--hi',action='store_true')
    args=p.parse_args()
    workspace=Path.cwd()
    # Work in an explicitly selected existing directory; no argv path reaches
    # a filesystem sink. Language selects one of two constant filename sets.
    if args.action in ('prepare','validate'):
        base,expanded,challenge_name,prior_name,final_name,result_name=LOCAL_NAMES[args.language]
        challenge=read(workspace/challenge_name) if args.challenge else None
        if args.action=='prepare':
            if args.prior_review and not args.challenge:
                raise ValueError('prior_requires_challenge')
            prior=read(workspace/prior_name) if args.prior_review else None
            prepare(args.language,workspace/(expanded if args.challenge else base),challenge,prior)
            return 0
        result=score(snapshot(args.language,challenge),read(workspace/(final_name if args.challenge else prior_name)))
        write(workspace/result_name,result)
    else:
        if not (args.mr or args.hi):
            raise ValueError('select_language_for_aggregation')
        results={}
        for lang in LANGUAGES:
            if getattr(args,lang):
                _,_,challenge_name,_,final_name,_=LOCAL_NAMES[lang]
                results[lang]=score(snapshot(lang,read(workspace/challenge_name)),read(workspace/final_name))
            else:
                results[lang]=None
        result=aggregate(results)
        write(workspace/'bilingual-result.json',result)
    print(json.dumps(result,indent=2))
    return 0 if result['status'].startswith('PASS') else 2


if __name__=='__main__':
    try: sys.exit(main())
    except (ValueError,RuntimeError,OSError,TypeError,KeyError,UnicodeError,RecursionError) as exc:
        print('HOLD_REVIEW_INPUT:'+str(exc),file=sys.stderr);sys.exit(1)
