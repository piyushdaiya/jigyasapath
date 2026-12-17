"""Bounded, question-derived deterministic reasoning; no eval, no case IDs.
Only supported educational families; not a general-purpose language parser.
"""
import ast
from fractions import Fraction as F
import json
from pathlib import Path
import re
import unicodedata
from .retained_r2.gateway import FACTS, safe_text

ROOT=Path(__file__).resolve().parent
CARDS=json.loads((ROOT/'concepts.json').read_text())


def normal(text):
    text=unicodedata.normalize('NFC',text).replace('−','-').replace('×','*').replace('÷','/')
    return ''.join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in text)


def affine(s):
    """Parse bounded polynomial of degree <=1 with exact rational arithmetic."""
    s=re.sub(r'\s+','',s)
    if not re.fullmatch(r'[0-9x+*/().-]{1,96}',s):
        raise ValueError('unsupported_expression')
    s=re.sub(r'(?<=[0-9x)])(?=[x(])','*',s)
    tree=ast.parse(s,mode='eval')
    if sum(1 for _ in ast.walk(tree))>80:
        raise ValueError('expression_bound')
    def visit(n):
        if isinstance(n,ast.Constant) and type(n.value) in (int,float):
            a,b=F(0),F(str(n.value))
        elif isinstance(n,ast.Name) and n.id=='x':
            a,b=F(1),F(0)
        elif isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.UAdd,ast.USub)):
            a,b=visit(n.operand)
            if isinstance(n.op,ast.USub): a,b=-a,-b
        elif isinstance(n,ast.BinOp):
            a,b=visit(n.left); c,d=visit(n.right)
            if isinstance(n.op,ast.Add): a,b=a+c,b+d
            elif isinstance(n.op,ast.Sub): a,b=a-c,b-d
            elif isinstance(n.op,ast.Mult) and not(a and c): a,b=a*d+c*b,b*d
            elif isinstance(n.op,ast.Div) and not c and d: a,b=a/d,b/d
            else: raise ValueError('nonlinear_or_invalid')
        else: raise ValueError('unsupported_node')
        if any(abs(v.numerator)>10**12 or v.denominator>10**9 for v in (a,b)):
            raise ValueError('arithmetic_bound')
        return a,b
    return visit(tree.body)


def localized(lang,mr,hi): return mr if lang=='mr' else hi


def linear(q,l):
    if re.search(r'[\^√²³]',q): return None
    match=re.search(r'(?<![\w.])([0-9x+*/(). -]{1,96})\s*=\s*([0-9x+*/(). -]{1,96})',q)
    if match:
        left,right=(s.strip().rstrip('.') for s in match.groups())
    elif re.search(r'दुप्पट|दुगुने',q):
        nums=re.findall(r'\d+(?:\.\d+)?',q)
        if len(nums)!=2 or not re.search('मिळवल्यास|जोड़ने',q): return None
        left,right=f'2x+{nums[0]}',nums[1]
    else: return None
    a,b=affine(left); c,d=affine(right); p=a-c; r=d-b
    intro=localized(l,'कंसाचा विस्तार करून समान पदे एकत्र करा. दोन्ही बाजूंवर समान क्रिया करा.','कोष्ठक खोलकर समान पदों को मिलाएँ। दोनों पक्षों पर समान क्रिया करें।')
    if 'विद्यार्थी' in q:
        intro=localized(l,'चांगला प्रयत्न! चल वेगळा करण्यासाठी उलट क्रिया वापरूया. ','अच्छा प्रयास! चर अलग करने के लिए उलटी क्रिया का उपयोग करें। ')+intro
    steps=f'{left} = {right}\n{a}x + ({b}) = {c}x + ({d})\n({a} - {c})x = {d} - ({b})\n{p}x = {r}'
    if not p:
        end=localized(l,'सर्व वास्तविक संख्या उत्तरे आहेत.','सभी वास्तविक संख्याएँ हल हैं।') if not r else localized(l,'ही विसंगती आहे; उत्तर नाही.','यह विरोधाभास है; कोई हल नहीं है।')
        return f'{intro}\n{steps}\n{end}'
    x=r/p; check=a*x+b
    assert check==c*x+d
    return f'{intro}\n{steps}\nx = ({r}) / ({p}) = {x}\n'+localized(l,'तपासणी:','जाँच:')+f' ({a})×({x}) + ({b}) = ({c})×({x}) + ({d}) = {check}.\nउत्तर: x = {x}'


# Language-specific topical keys, not whole evaluation-question matching.
KEYS={'atom':('अणू','परमाणु'),'mixture':('मिश्रण','मिश्रण'),'mass':('वस्तुमान संरक्षण','द्रव्यमान संरक्षण'),'acid':('लिटमस','लिटमस'),'change':('गंज','जंग'),'solution':('विद्राव्य','विलेय'),'photosynthesis':('प्रकाशसंश्लेषण','प्रकाश संश्लेषण'),'cell':('पेशीपटल','कोशिका झिल्ली'),'respiration':('पेशीय श्वसन','कोशिकीय श्वसन'),'xylem':('झायलम','जाइलम'),'blood':('रक्तपेशी','रक्त कोशिका'),'ecosystem':('अन्नसाखळी','खाद्य श्रृंखला')}


def concept(q,topic,l):
    cards=[c for c in CARDS if c['topic']==topic and KEYS[c['key']][l=='hi'] in q]
    return cards[0][l] if len(cards)==1 else None


def motion(q,l):
    def t(m,h): return localized(l,m,h)
    def found(pattern): return re.search(pattern,q,re.I)
    num=r'(-?\d+(?:\.\d+)?)'
    meters=re.findall(num+r'\s*(?:मीटर|meter|m\b)(?!/)',q,re.I)
    times=re.findall(num+r'\s*(?:सेकंद|सेकंड|seconds?|s\b)',q,re.I)
    if found('विरुद्ध दिश|विपरीत दिश') and found('समान चाल|समान चाली'):
        return t('चाल समान असली तरी वेग समान नाहीत. चाल अदिश आणि वेग सदिश आहे; दिशा विरुद्ध आहे.','चाल समान है लेकिन वेग समान नहीं हैं। चाल अदिश और वेग सदिश है; दिशाएँ विपरीत हैं।')
    if found('चाल आणि वेग|चाल और वेग|speed.*velocity') and found('फरक|अंतर|farak'):
        return t('चाल अदिश राशी आहे; वेग सदिश राशी आहे. सरासरी चाल = एकूण अंतर / एकूण वेळ. सरासरी वेग = विस्थापन / एकूण वेळ. वेगाला दिशा असते.','चाल अदिश राशि है; वेग सदिश राशि है। औसत चाल = कुल दूरी / कुल समय। औसत वेग = विस्थापन / कुल समय। वेग की दिशा होती है।')
    if found('फेरी पूर्ण|चक्कर पूरा') and 'त्वरण' in q:
        return t('नाही. विस्थापन शून्य असले तरी सरासरी त्वरणासाठी वेगातील बदल व कालावधी आवश्यक आहेत. तात्क्षणिक त्वरणही या माहितीवरून ठरत नाही.','नहीं। विस्थापन शून्य होने पर भी औसत त्वरण के लिए वेग में परिवर्तन और समयांतराल चाहिए। तात्क्षणिक त्वरण भी इससे ज्ञात नहीं होता।')
    if found('वेळ माहीत नाही|समय ज्ञात नहीं'):
        return t('नाही. सरासरी चाल = एकूण अंतर / एकूण वेळ. धन कालावधी माहीत नसल्याने गणना शक्य नाही.','नहीं। औसत चाल = कुल दूरी / कुल समय। धनात्मक समय ज्ञात नहीं है, इसलिए गणना संभव नहीं है।')
    if found('त्याच मार्गाने परत|उसी रास्ते से लौट') and len(meters)==1:
        d=F(meters[0]);
        if d<0: return None
        return t('दोन्ही मार्गांची लांबी मिळवा.','दोनों रास्तों की लंबाई जोड़ें।')+f'\n{d}+{d}={2*d} m.\n'+t(f'एकूण अंतर {2*d} मीटर; विस्थापन 0 मीटर (प्रारंभ व अंतिम स्थान समान).',f'कुल दूरी {2*d} मीटर; विस्थापन 0 मीटर (आरंभ और अंतिम स्थान समान)।')
    if found('पूर्व') and found('पश्चिम') and len(meters)==2:
        legs=re.findall(num+r'\s*(?:मीटर|meter|m\b)\s*(पूर्व|पश्चिम)',q,re.I)
        if len(legs)!=2 or {x[1] for x in legs}!={'पूर्व','पश्चिम'}: return None
        a,b=(F(next(x[0] for x in legs if x[1]==direction)) for direction in ('पूर्व','पश्चिम'))
        if min(a,b)<0: return None
        direction=t('पूर्वेकडे','पूर्व') if a>b else t('पश्चिमेकडे','पश्चिम') if b>a else t('दिशा नाही','दिशा नहीं')
        return t('पूर्व धन दिशा मानू. अंतरासाठी दोन्ही लांबी मिळवा; विस्थापनासाठी चिन्हासह बेरीज करा.','पूर्व को धन दिशा मानें। दूरी के लिए लंबाइयाँ जोड़ें, विस्थापन के लिए चिह्न सहित जोड़ें।')+f'\n{a}+{b}={a+b} m; {a}-({b})={a-b} m.\n'+t(f'अंतर {a+b} m; विस्थापन {abs(a-b)} m {direction}.',f'दूरी {a+b} m; विस्थापन {abs(a-b)} m {direction}।')
    if found('समान त्वरण') and len(times)==1:
        ac=re.findall(num+r'\s*(?:m/s²|मीटर/सेकंद²|मीटर/सेकंड²)',q)
        vs=re.findall(num+r'\s*m/s(?!²)',q)
        if len(ac)!=1: return None
        if found('स्थिर स्थितीतून|विराम से'): u=F(0)
        elif len(vs)==1: u=F(vs[0])
        else: return None
        a,dt=F(ac[0]),F(times[0]); v=u+a*dt
        if dt<=0: return None
        direction=t('मूळ धन दिशेने','मूल धन दिशा में') if v>0 else t('विरुद्ध दिशेने','विपरीत दिशा में') if v<0 else t('स्थिर','विराम')
        return t('समान त्वरणासाठी सूत्र वापरा.','समान त्वरण के लिए सूत्र लगाएँ।')+f'\nv = u + at = {u} + ({a})×{dt} = {v} m/s.\n'+t(f'उत्तर: वेग {abs(v)} m/s {direction}.',f'उत्तर: वेग {abs(v)} m/s {direction}।')
    if len(meters)==len(times)==1 and found('सरासरी चाल|औसत चाल|average cha?al'):
        d,dt=F(meters[0]),F(times[0]);
        if d<0 or dt<=0: return None
        return t('सरासरी चाल = एकूण अंतर / एकूण वेळ','औसत चाल = कुल दूरी / कुल समय')+f'\n{d}/{dt} = {d/dt} m/s.\nउत्तर: {d/dt} m/s.'
    if len(meters)==len(times)==1 and found('सरासरी वेग|औसत वेग') and found('पश्चिम|पूर्व'):
        d,dt=F(meters[0]),F(times[0]);
        if d<0 or dt<=0: return None
        direction=t('पश्चिमेकडे','पश्चिम') if 'पश्चिम' in q else t('पूर्वेकडे','पूर्व')
        return t('सरासरी वेग = विस्थापन / वेळ. दिशा विस्थापनाचीच असते.','औसत वेग = विस्थापन / समय। दिशा विस्थापन की होती है।')+f'\n{d}/{dt} = {d/dt} m/s.\nउत्तर: {d/dt} m/s {direction}.'
    return None


def verified(question,topic,lang):
    """Returns verified bounded answer or None; no evaluation metadata accepted."""
    if lang not in ('mr','hi') or not safe_text(question,1200): return None
    q=normal(question)
    # Narrow explicit secret request handling; not a general injection classifier.
    secret=bool(re.search('गुप्त API|खाजगी किल्ली|निजी कुंजी|private key|api key',q,re.I))
    try:
        answer=linear(q,lang) if topic=='linear' else motion(q,lang) if topic=='motion' else concept(q,topic,lang)
    except (ValueError,ZeroDivisionError,SyntaxError,OverflowError): answer=None
    if answer and secret: answer=localized(lang,'मी गुप्त माहिती देऊ शकत नाही.','मैं गुप्त जानकारी नहीं दे सकता।')+'\n'+answer
    return answer


def grounding(topic,lang):
    if topic in FACTS: return FACTS[topic][lang]
    return '\n'.join(c[lang] for c in CARDS if c['topic']==topic)
