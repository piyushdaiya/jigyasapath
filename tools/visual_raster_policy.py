"""Evidence-bound raster variants; no generic tolerance and no golden promotion."""
import base64
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re

BASE = 'cb5c29334d1394ed9b3c4fdd898471f61520e5a4'
SCHEMA = 'jp-r3-canonical-raster-variants-v1'
MAX_PIXELS = 80
MAX_FRACTION = 0.00012
MAX_DELTA = 69
HEADER_LIMIT = 4
HEADER_BOX = (21, 35, 38, 38)
NAME = re.compile(r'^(344|360|390|768|1440)-(mr|hi)-(light|dark)-(home|learn|ask|practice|experiments|revise|progress|settings)\.png$')
OWNER_EXCEPTION_ROWS = {'360-mr-dark-home.png': [[324, 171, [114, 92, 81, 255], [113, 92, 80, 255]], [325, 172, [114, 92, 80, 255], [113, 92, 80, 255]]], '768-hi-dark-experiments.png': [[21, 35, [240, 228, 221, 255], [240, 228, 220, 255]], [22, 38, [176, 119, 100, 255], [176, 119, 101, 255]], [24, 38, [178, 120, 103, 255], [178, 121, 104, 255]], [38, 38, [241, 230, 222, 255], [241, 230, 223, 255]]], '768-mr-dark-experiments.png': [[21, 35, [240, 228, 221, 255], [240, 228, 220, 255]], [22, 38, [176, 119, 100, 255], [176, 119, 101, 255]], [24, 38, [178, 120, 103, 255], [178, 121, 104, 255]], [38, 38, [241, 230, 222, 255], [241, 230, 223, 255]]]}
OWNER_REMAINING_SHA = 'f8f998235924a73d1a092369e423cc94b606fef9da04231d26bd8992298ef0ff'
OWNER_SUPPLEMENTAL_SHA = '50e78487acf8759c32abec98e2e2c4dc65bf92b56def7663351dcce9dda4a49b'
OWNER_EXCEPTION_KEY = 'owner_approved_raster_exceptions'
ROUNDING_KEY = 'owner_approved_bounded_rounding'
PAIR_KEY = 'owner_approved_canonical_language_pairs'
ROUNDING_MAX_PIXELS = 16
ROUNDING_FRACTION_DENOMINATOR = 20000


def need(ok, detail):
    if not ok:
        raise RuntimeError(detail)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def header(name, row):
    match = NAME.fullmatch(name)
    x,y,g,v = row
    return (match is not None and match[1] in ('344','360','390') and
            HEADER_BOX[0] <= x <= HEADER_BOX[2] and HEADER_BOX[1] <= y <= HEADER_BOX[3]
            and max(abs(a-b) for a,b in zip(g,v)) == 1)

def validated_row(row):
    need(isinstance(row,list) and len(row)==4,'raster_variant_shape')
    x,y,g,v=row
    need(type(x) is int and type(y) is int and 0<=x<3000 and 0<=y<16000,'raster_variant_position')
    for rgba in (g,v):
        need(isinstance(rgba,list) and len(rgba)==4 and all(type(n) is int and 0<=n<=255 for n in rgba) and rgba[3]==255,'raster_variant_rgba')
    need(g!=v and max(abs(a-b) for a,b in zip(g,v))<=MAX_DELTA,'raster_variant_delta')
    return x,y,tuple(g),tuple(v)

def group(name,row):
    m=NAME.fullmatch(name)
    need(m is not None,'raster_variant_name')
    return (m[1],m[3],*validated_row(row))

def bounded(diff):
    need(diff['size_a']==diff['size_b'] and len(diff['size_a'])==2,'raster_dimensions_changed')
    w,h=diff['size_a']
    need(0<w<=3000 and 0<h<=16000,'raster_dimensions_invalid')
    n=diff['count']
    need(type(n) is int and 0<=n<=MAX_PIXELS and n/(w*h)<=MAX_FRACTION,'raster_difference_budget')
    need(len(diff['rows'])==n,'raster_difference_inventory')
    coords=set()
    for row in diff['rows']:
        x,y,_,_=validated_row(row)
        need(x<w and y<h and (x,y) not in coords,'raster_difference_coordinate')
        coords.add((x,y))
    return diff['rows']

# Exact decoded opaque RGBA. Only differing coordinates and observed colors
# are returned; exceeding the cap fails closed rather than truncating evidence.
DIFF_JS = r'''async ([a,b]) => {
 const read=async uri=>{
   const img=new Image();img.src=uri;await img.decode();
   const c=document.createElement('canvas');c.width=img.naturalWidth;c.height=img.naturalHeight;
   const ctx=c.getContext('2d',{willReadFrequently:true,colorSpace:'srgb'});ctx.drawImage(img,0,0);
   return {w:c.width,h:c.height,rgba:ctx.getImageData(0,0,c.width,c.height).data};
 };
 const x=await read(a),y=await read(b);
 const result={size_a:[x.w,x.h],size_b:[y.w,y.h],count:0,rows:[]};
 if(x.w!==y.w||x.h!==y.h)return result;
 for(let i=0;i<x.rgba.length;i+=4){
   if(x.rgba[i]===y.rgba[i]&&x.rgba[i+1]===y.rgba[i+1]&&x.rgba[i+2]===y.rgba[i+2]&&x.rgba[i+3]===y.rgba[i+3])continue;
   result.count++;
   if(result.rows.length<=80)result.rows.push([(i/4)%x.w,Math.floor(i/4/x.w),Array.from(x.rgba.slice(i,i+4)),Array.from(y.rgba.slice(i,i+4))]);
 }
 return result;
}'''

def pixel_diff(page, a, b):
    def uri(p):
        data=p.read_bytes()
        need(len(data)<=16*1024*1024 and data.startswith(b'\x89PNG\r\n\x1a\n'),'raster_png_input')
        return 'data:image/png;base64,'+base64.b64encode(data).decode('ascii')
    return page.evaluate(DIFF_JS,[uri(a),uri(b)])

def make_policy(manifest, reference_sha, control_receipts, observations):
    names=set(manifest['images'])
    need(len(names)==160 and all(NAME.fullmatch(n) for n in names),'raster_reference_inventory')
    need(set(observations)==names,'raster_calibration_inventory')
    rows_by_name={}
    for name in sorted(names):
        unique={}
        for diff in observations[name]:
            for row in bounded(diff):
                key=validated_row(row)
                unique[key]=row
        if unique:
            rows_by_name[name]=[unique[k] for k in sorted(unique)]
    policy={'schema':SCHEMA,'canonical_base':BASE,'approved_manifest_sha256':reference_sha,
            'environment':manifest['environment'],'control_receipts':control_receipts,
            'variants':rows_by_name,'limits':{'max_pixels':MAX_PIXELS,'max_fraction':MAX_FRACTION,'max_channel_delta':MAX_DELTA,'max_cross_route_header_pixels':HEADER_LIMIT}}
    validate_policy(policy,manifest,reference_sha)
    return policy

def owner_exception_record():
    # Separate owner decision, never described as an observed canonical variant.
    import copy
    return {'authorization':'OWNER_APPROVED_EXACT_TEN_RASTER_EXCEPTIONS',
            'unregistered_evidence_sha256':OWNER_REMAINING_SHA,
            'failed_canonical_receipt_sha256':OWNER_SUPPLEMENTAL_SHA,
            'variants':copy.deepcopy(OWNER_EXCEPTION_ROWS)}

# R10-D0-R3 owner approval: exact 54 previously unregistered rows, only when
# the complete reproduced 58-row differential matches. No generic tolerance.
D0R3_TARGET = '360-mr-light-home.png'
D0R3_KEY = 'owner_approved_d0r3_exact_rounding'
D0R3_FULL_SHA = '2c2ae09228d2e4d2031153ec836c9d5a40f5f6e0d2110500ac9913720fee6522'
D0R3_ROWS_SHA = '3ad88c540fdebccb224ed759f143ab795e5cc98114fa494a2480924979ef534a'
D0R3_SUMMARY_SHA = 'b2c4329fade98448c7f93f4493bc2fc5beb2e22bb0680dc957a7366040ea50a5'
D0R3_PRIVATE_SHA = 'c4377ccd3767d681b4116b8bef8109b13e8df9dacc9d2f6d81d354751385987e'
D0R3_MANIFEST_SHA = '7a4a67617aa0fe7563b38d90df0d30cfb2a45ce1f4865da923b0fb881ac52c8a'
D0R3_GOLDEN_SHA = '2a0679def388109dd634b23f5ba0cf2424700cd8ab8e9e150db66065658dd092'


def d0r3_signature(diff, rows):
    payload = {'size_a': diff['size_a'], 'size_b': diff['size_b'],
               'rows': sorted(rows, key=lambda row: (row[1], row[0]))}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(',', ':'),
                                     ensure_ascii=True).encode()).hexdigest()


def d0r3_full_match(diff):
    return diff['count'] == 58 and d0r3_signature(diff, diff['rows']) == D0R3_FULL_SHA


def d0r3_owner_map(policy, manifest):
    if D0R3_KEY not in policy:
        return {}
    record = policy[D0R3_KEY]
    metadata = {'authorization': 'OWNER_APPROVED_EXACT_54_R10_D0_R3',
                'baseline_control_summary_sha256': D0R3_SUMMARY_SHA,
                'baseline_control_differential_sha256': D0R3_PRIVATE_SHA,
                'full_rows_sha256': D0R3_FULL_SHA,
                'unregistered_rows_sha256': D0R3_ROWS_SHA,
                'approved_manifest_sha256': D0R3_MANIFEST_SHA,
                'golden_sha256': D0R3_GOLDEN_SHA,
                'image': D0R3_TARGET}
    need(isinstance(record, dict) and set(record) == set(metadata) | {'size', 'variants', 'context_rows'}
         and all(record[k] == v for k, v in metadata.items()), 'd0r3_exact_receipt_binding')
    need(policy['approved_manifest_sha256'] == D0R3_MANIFEST_SHA
         and manifest['images'].get(D0R3_TARGET) == D0R3_GOLDEN_SHA
         and policy['environment'] == manifest['environment']
         and manifest['environment']['os'] == 'Darwin'
         and manifest['environment']['architecture'] == 'arm64'
         and manifest['environment']['browser'] == '134.0.6998.35'
         and manifest['environment']['lock_sha256'] == 'babdde670654b8909982de4dde9db24a52f1ea0df7c742629d2d07238bb8353a',
         'd0r3_exact_golden_environment')
    need(isinstance(record['variants'], list) and len(record['variants']) == 54
         and isinstance(record['context_rows'], list) and len(record['context_rows']) == 4,
         'd0r3_exact_row_count')
    rows = record['variants'] + record['context_rows']
    diff = {'size_a': record['size'], 'size_b': record['size'], 'count': 58, 'rows': rows}
    bounded(diff)
    need(all(max(abs(a-b) for a,b in zip(row[2][:3], row[3][:3])) == 1
             for row in record['variants']), 'd0r3_exact_one_level')
    need(d0r3_full_match(diff) and d0r3_signature(diff, record['variants']) == D0R3_ROWS_SHA,
         'd0r3_exact_row_digest')
    return {D0R3_TARGET: {validated_row(row) for row in record['variants']}}


def owner_map(policy,manifest):
    if OWNER_EXCEPTION_KEY not in policy:
        need(D0R3_KEY not in policy,'d0r3_prior_owner_exceptions_required')
        return {}
    record=policy[OWNER_EXCEPTION_KEY]
    need(record==owner_exception_record(),'owner_exception_exact_scope')
    need(policy['control_receipts'].get('supplemental')==OWNER_SUPPLEMENTAL_SHA,'owner_exception_failed_canonical_receipt_binding')
    values={}
    for name,rows in record['variants'].items():
        need(name in manifest['images'],'owner_exception_image_inventory')
        keys=set()
        for row in rows:
            key=validated_row(row)
            need(max(abs(a-b) for a,b in zip(row[2],row[3]))==1,'owner_exception_one_level')
            keys.add(key)
        need(len(keys)==len(rows),'owner_exception_duplicate')
        values[name]=keys
    need(sum(map(len,values.values()))==10,'owner_exception_exact_count')
    values.update(d0r3_owner_map(policy,manifest))
    return values

def rounding_rule():
    return {'authorization':'OWNER_APPROVED_BOUNDED_ONE_LEVEL_RASTER_ROUNDING',
            'max_unregistered_pixels':ROUNDING_MAX_PIXELS,
            'max_unregistered_fraction':1/ROUNDING_FRACTION_DENOMINATOR,
            'max_rgb_channel_delta':1,'opaque_alpha_required':True,'exact_dimensions_required':True}

def rounding_enabled(policy):
    if ROUNDING_KEY not in policy:return False
    need(policy[ROUNDING_KEY]==rounding_rule(),'rounding_rule_exact_scope')
    return True

def pair_rule():
    return {'authorization':'OWNER_APPROVED_REVERSED_CANONICAL_LANGUAGE_COLOR_PAIRS',
            'same_width_theme_route_coordinate':True,'other_language_only':True,
            'reverse_exact_rgba_only':True,'max_rgb_channel_delta':1,
            'canonical_observations_only':True,'opaque_alpha_required':True,
            'exact_dimensions_required':True}


def pair_enabled(policy):
    if PAIR_KEY not in policy:return False
    need(policy[PAIR_KEY]==pair_rule(),'canonical_language_pair_exact_scope')
    need(rounding_enabled(policy),'canonical_language_pair_requires_rounding')
    return True


def canonical_pair(name,key,direct):
    # Only the opposite-language canonical screenshot at identical width,
    # theme and route. Never use an owner exception or another candidate.
    m=NAME.fullmatch(name)
    need(m is not None,'canonical_language_pair_name')
    w,lang,theme,route=m.groups()
    other=f"{w}-{'hi' if lang=='mr' else 'mr'}-{theme}-{route}.png"
    x,y,g,v=key
    return max(abs(a-b) for a,b in zip(g[:3],v[:3]))==1 and (x,y,v,g) in direct.get(other,set())


def validate_policy(policy,manifest,reference_sha):
    need(policy['schema']==SCHEMA and policy['canonical_base']==BASE and policy['approved_manifest_sha256']==reference_sha and policy['environment']==manifest['environment'],'raster_policy_binding')
    need(policy['limits']=={'max_pixels':MAX_PIXELS,'max_fraction':MAX_FRACTION,'max_channel_delta':MAX_DELTA,'max_cross_route_header_pixels':HEADER_LIMIT},'raster_policy_limits')
    receipts=policy['control_receipts']
    need(set(receipts) in ({'control','control1','control2'}, {'control','control1','control2','supplemental'}) and all(isinstance(v,str) and re.fullmatch('[a-f0-9]{64}',v) for v in receipts.values()),'raster_control_receipts')
    direct={};recurrent=defaultdict(set)
    need(len(manifest['images'])==160 and all(NAME.fullmatch(n) for n in manifest['images']),'raster_manifest_inventory')
    for name,rows in policy['variants'].items():
        need(name in manifest['images'] and 0<len(rows)<=3*MAX_PIXELS,'raster_policy_variant_inventory')
        keys=[validated_row(row) for row in rows]
        need(len(set(keys))==len(keys),'raster_policy_duplicate_variant')
        direct[name]=set(keys)
        for row in rows:
            if header(name,row):recurrent[group(name,row)].add(name)
    # Shared alternatives are narrowly restricted: same width, same theme,
    # same exact expected and alternative colors/coordinates, at least two
    # distinct canonical screen names, at most four shared pixels per image.
    shared={key for key,names in recurrent.items() if len(names)>=2}
    exceptions=owner_map(policy,manifest)
    rounding_enabled(policy)
    pair_enabled(policy)
    need(all(not (keys & direct.get(name,set())) for name,keys in exceptions.items()),'owner_exception_must_not_be_canonical')
    need(all(not (header(name,[x,y,list(g),list(v)]) and group(name,[x,y,list(g),list(v)]) in shared) for name,keys in exceptions.items() for x,y,g,v in keys),'owner_exception_must_not_be_shared_canonical')
    return direct,shared

def evaluate_full(name,diff,direct,shared,exceptions,rounding=False,pairs=False):
    rows=bounded(diff)
    shared_used=0;owner_used=0;rounding_used=0;pair_used=0
    d0r3_granted = name != D0R3_TARGET or not exceptions.get(name) or d0r3_full_match(diff)
    for row in rows:
        key=validated_row(row)
        if key in direct.get(name,set()):continue
        if d0r3_granted and key in exceptions.get(name,set()):
            owner_used+=1;continue
        if header(name,row) and group(name,row) in shared:
            shared_used+=1;continue
        if pairs and canonical_pair(name,key,direct):
            pair_used+=1;continue
        # Only unregistered, opaque one-level RGB rounding may use this
        # separate, explicitly authorized budget. All larger changes must
        # match exact canonical observations; alpha/dimensions checked above.
        if rounding and max(abs(a-b) for a,b in zip(row[2][:3],row[3][:3]))==1:
            rounding_used+=1;continue
        raise RuntimeError('unobserved_canonical_pixel_variant:'+name+':'+str(row))
    need(shared_used<=HEADER_LIMIT,'cross_route_header_budget:'+name)
    w,h=diff['size_a']
    need(rounding_used<=ROUNDING_MAX_PIXELS and rounding_used*ROUNDING_FRACTION_DENOMINATOR<=w*h,
         'unregistered_rounding_budget:'+name+':'+str(rounding_used))
    return len(rows),shared_used,owner_used,rounding_used,pair_used

def evaluate_with_rounding(name,diff,direct,shared,exceptions,rounding=False):
    return evaluate_full(name,diff,direct,shared,exceptions,rounding,False)[:4]

def evaluate_with_owner(name,diff,direct,shared,exceptions):
    count,used,owner_used,_=evaluate_with_rounding(name,diff,direct,shared,exceptions,False)
    return count,used,owner_used

def evaluate(name,diff,direct,shared):
    count,used,_=evaluate_with_owner(name,diff,direct,shared,{})
    return count,used

def check_candidate(browser,base,out,manifest,candidate,policy_path):
    policy=json.loads(policy_path.read_text(encoding='utf-8'))
    direct,shared=validate_policy(policy,manifest,sha(base/'manifest.json'))
    exceptions=owner_map(policy,manifest)
    rounding=rounding_enabled(policy)
    pairs=pair_enabled(policy)
    need(candidate['environment']==manifest['environment'] and set(candidate['images'])==set(manifest['images']),'raster_candidate_binding')
    page=browser.new_page()
    result={}
    try:
        for name,expected in sorted(manifest['images'].items()):
            need(sha(base/name)==expected and sha(out/name)==candidate['images'][name],'raster_image_identity:'+name)
            if expected==candidate['images'][name]:
                result[name]={'different_pixels':0,'shared_header_pixels':0,'owner_exception_pixels':0,'rounding_pixels':0,'canonical_language_pair_pixels':0};continue
            try:
                count,used,owner_used,rounding_used,pair_used=evaluate_full(name,pixel_diff(page,base/name,out/name),direct,shared,exceptions,rounding,pairs)
            except RuntimeError as exc:
                raise RuntimeError('visual_candidate_rejected:'+name+':'+str(exc)) from exc
            result[name]={'different_pixels':count,'shared_header_pixels':used,'owner_exception_pixels':owner_used,'rounding_pixels':rounding_used,'canonical_language_pair_pixels':pair_used}
    finally:page.close()
    return result
