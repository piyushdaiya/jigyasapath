"""Server-rendered login and pilot chrome using the approved earth palette."""
from html import escape
from pathlib import Path

import review

from .store import review_state, need

ROOT=Path(__file__).resolve().parent
BASE_CSP="default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'self'; worker-src 'none'"
TEACHER_BOOTSTRAP="""
import('/pilot/client.js').then(m=>{
m.revalidateOnBack(window);
m.bindTeacher(document,{language:lang,revision:D.pilot_revision,submitted:D.pilot_submitted,getReview:()=>review,getChallenge:()=>challenge},m.postJSON,()=>location.reload());
}).catch(()=>{document.getElementById('status').textContent='Unable to initialize protected review.';});
"""


def shell(title,content):
    return f'''<!doctype html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)} · JigyasaPath</title><link rel="stylesheet" href="/pilot/pilot.css"></head><body class="pilot-page"><header class="pilot-header"><img src="/pilot/mark.svg" alt=""><div><strong>जिज्ञासापथ · JigyasaPath</strong><small>Protected educational proof of concept</small></div></header><main class="pilot-main">{content}</main></body></html>'''


def landing():
    return shell('Sign in','''<h1>Learn and review in your language</h1><p>Private proof of concept for Marathi and Hindi STEM learning. Use the account invitation supplied by the pilot administrator.</p><div class="pilot-grid"><section class="pilot-card"><h2>Student · विद्यार्थी / छात्र</h2><p>Ask questions, explore original lessons and practice Standard 9 STEM topics.</p><a class="pilot-btn" href="/student/login">Student sign in</a></section><section class="pilot-card"><h2>Teacher · शिक्षक</h2><p>Review your assigned language, rate answers and author independent challenges.</p><a class="pilot-btn" href="/teacher/login">Teacher sign in</a></section></div><p class="pilot-note">Synthetic pilot only. Do not enter student names, contact information or other personal data. Formal educational validation remains pending.</p>''')


def login_page(role,activate=False,failed=False):
    need(role in ('student','teacher'),'role_denied')
    kind=role.title()
    action='activate' if activate else 'login'
    title=f'{kind} '+('account activation' if activate else 'sign in')
    local_title='विद्यार्थी प्रवेश / छात्र प्रवेश' if role=='student' else 'शिक्षक प्रवेश / शिक्षक साइन इन'
    if activate:local_title='खाते सक्रिय करा / खाता सक्रिय करें'
    invite='<label for="invite">Invitation code <span lang="mr">आमंत्रण कोड</span> / <span lang="hi">आमंत्रण कोड</span></label><input id="invite" name="invite" required maxlength="43" autocomplete="off" spellcheck="false">' if activate else ''
    link=f'<p><a href="/{role}/login">Return to sign in</a></p>' if activate else f'<p><a href="/{role}/activate">First visit? Activate your invitation</a></p>'
    msg='<p class="pilot-warning" role="alert">Request not accepted. Check your invitation or sign-in details and try again.</p>' if failed else ''
    hint='Use your assigned pseudonym. The teacher language is set by the administrator.' if role=='teacher' else 'Use your assigned pseudonym. Both learning languages are available.'
    instruction='Choose a password of 12 to 128 characters.' if activate else 'Enter your password.'
    return shell(title,f'''<h1>{title}</h1><p>{local_title}</p><section class="pilot-card"><p>{hint}</p>{msg}<form action="/{role}/{action}" method="post"><label for="alias">Account pseudonym <span lang="mr">टोपणनाव</span> / <span lang="hi">उपनाम</span></label><input id="alias" name="alias" required maxlength="32" autocomplete="username" spellcheck="false">{invite}<label for="password">Password <span lang="mr">संकेतशब्द</span> / <span lang="hi">पासवर्ड</span></label><input id="password" name="password" type="password" required minlength="12" maxlength="128" autocomplete="{'new-password' if activate else 'current-password'}"><p class="pilot-note">{instruction}</p><button class="pilot-btn" type="submit">{'Activate account' if activate else 'Sign in'}</button></form>{link}<p><a href="/">Choose a different role</a></p></section>''')


def logout_bar(text,label='Sign out'):
    return f'<div class="pilot-bar"><span>{escape(text)}</span><form method="post" action="/logout"><button id="pilot-logout" class="pilot-btn" type="submit">{escape(label)}</button></form></div>'


def student_page(dist):
    raw=(dist/'index.html').read_text(encoding='utf-8')
    need(raw.count('</head>')==1 and raw.count('<body>')==1 and '<div id="root"></div>' in raw,'student_build_shape')
    # The blocking script runs before the retained React module. No original asset changes.
    return raw.replace('<head>','<head><script src="/pilot/student.js"></script><link rel="stylesheet" href="/pilot/pilot.css">',1).replace('<body>','<body>'+logout_bar('Student pilot · progress is session-only'),1)


def teacher_page(store,identity):
    lang=identity[2]
    data=review_state(store,identity)
    mr=lang=='mr'
    text=review.read(review.ROOT/f'qualification/teacher-{lang}-labels.json')
    text.update({
        'private':'खाजगी · प्रवेश सुरक्षित' if mr else 'निजी · सुरक्षित प्रवेश',
        'export':'मसुदा जतन करा' if mr else 'मसौदा सहेजें',
        'challengeNotice':'उत्तर पाहण्यापूर्वी प्रश्न आणि संदर्भ तयार करा. सर्व १०८ मूल्यांकन पूर्ण झाल्यावर आव्हाने सादर करा.' if mr else 'उत्तर देखने से पहले प्रश्न और संदर्भ तैयार करें। सभी १०८ मूल्यांकन पूरे होने पर चुनौतियाँ प्रस्तुत करें।',
        'challengeDemo':'स्वयंघोषित पात्रता; शिक्षकाची औपचारिक ओळख पडताळलेली नाही.' if mr else 'स्व-घोषित योग्यता; शिक्षक की औपचारिक पहचान सत्यापित नहीं है।',
        'exportChallenge':'आव्हाने सादर करा' if mr else 'चुनौतियाँ प्रस्तुत करें',
        'footer':'खाजगी शिक्षक POC · फक्त मराठी · औपचारिक पडताळणी बाकी' if mr else 'निजी शिक्षक POC · केवल हिन्दी · औपचारिक सत्यापन बाकी',
        'privacy':'प्रवेशाशी जोडलेले टोपणनाव. वैयक्तिक किंवा विद्यार्थी माहिती देऊ नका.' if mr else 'खाते से जुड़ा उपनाम। व्यक्तिगत या विद्यार्थी जानकारी न दें।',
    })
    data['text']=text
    page=review.render_html(lang,data)
    old=(review.ROOT/'qualification/review.js').read_text()
    new=old+TEACHER_BOOTSTRAP
    need(page.count(old)==1,'teacher_script_binding')
    page=page.replace(old,new,1).replace(review.csp_hash(old),review.csp_hash(new),1)
    page=page.replace("script-src 'sha256-","script-src 'self' 'sha256-",1).replace("connect-src 'none'","connect-src 'self'",1).replace("form-action 'none'","form-action 'self'",1)
    page=page.replace("style-src 'sha256-","style-src 'self' 'sha256-",1).replace('</head>','<link rel="stylesheet" href="/pilot/pilot.css"></head>',1)
    page=page.replace('Private educational review · offline · self-attested, not authenticated','Protected teacher pilot · signed account · qualification self-attested',1)
    page=page.replace('<main id="main"',logout_bar('मराठी शिक्षक' if mr else 'हिन्दी शिक्षक','बाहेर पडा' if mr else 'साइन आउट')+'<main id="main"',1)
    button='अंतिम मूल्यांकन सादर करा' if mr else 'अंतिम मूल्यांकन प्रस्तुत करें'
    page=page.replace('<div class="toolbar">','<div class="toolbar"><button id="submit-final" hidden type="button">'+button+'</button>',1)
    if data['pilot_submitted']:
        summary='सादर केलेले मूल्यांकन सुरक्षित ठेवले आहे.' if mr else 'प्रस्तुत मूल्यांकन सुरक्षित रखा गया है।'
        page=page.replace('<p id="status" role="status" class="small"></p>',f'<p id="status" role="status" class="small">{summary} · {escape(data["pilot_status"])}</p>',1)
    # Meta CSP and header jointly enforce the same script/style hashes and no framing.
    template=(review.ROOT/'qualification/review.html').read_text()
    style=template.partition('<style>')[2].partition('</style>')[0]
    csp=BASE_CSP.replace("script-src 'self'","script-src 'self' '"+review.csp_hash(new)+"'").replace("style-src 'self'","style-src 'self' '"+review.csp_hash(style)+"'")
    return page,csp
