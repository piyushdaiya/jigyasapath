"""Server-rendered implementation of the approved R6 administration design."""
from datetime import datetime, timezone
from html import escape as e

LANG = {'mr':'Marathi · मराठी','hi':'Hindi · हिन्दी','both':'Marathi & Hindi','none':'None'}
NAV = {'overview':'Overview','students':'Students','teachers':'Teacher approvals','codes':'Enrollment codes',
       'accounts':'Account lifecycle','identity':'Managed identity'}


def shell(title, body):
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} · JigyasaPath</title><link rel="stylesheet" href="/r6/admin.css"></head><body>
<a href="#main" class="skip">Skip to main content</a><header class="site-header"><div class="header-inner">
<a class="brand" href="/" aria-label="JigyasaPath home"><img src="/pilot/mark.svg" alt="" width="46" height="46"><span><strong lang="mr">जिज्ञासापथ</strong><span>JigyasaPath</span></span></a>
<div class="header-right"><span class="preview-label">Local synthetic POC</span><a class="subtle-link" href="/">Home</a></div></div></header>
<main id="main" tabindex="-1">{body}</main><footer class="footer"><span>JigyasaPath · Protected educational POC</span><span>No real student data · Hosted identity not activated</span></footer></body></html>"""


def card(title, lead, body, error=False):
    msg = '<p class="notice error" role="alert">Request not accepted. Check your permissions and information.</p>' if error else ''
    return shell(title,f'<section class="center narrow"><a class="back" href="/">← Back to home</a><h1>{e(title)}</h1><p class="lead">{e(lead)}</p><div class="form-card">{msg}{body}</div></section>')


def landing():
    return shell('Welcome', '''<section class="center"><p class="eyebrow">Learn and review · Standard 9</p>
<h1>Welcome to JigyasaPath</h1><p class="lead">Explore Marathi and Hindi STEM learning, or help validate educational answers as a teacher.</p>
<div class="role-grid"><article class="role-card"><h2>Student <span lang="mr">· विद्यार्थी</span></h2><p>Learn in Marathi or Hindi, ask STEM questions and practice at your own pace.</p><div class="actions"><a class="btn" href="/student/login">Student sign in</a><a class="btn secondary" href="/enroll">Enroll with a code</a></div></article>
<article class="role-card"><h2>Teacher <span lang="hi">· शिक्षक</span></h2><p>Apply for a language-specific reviewer account, then review answers and independent challenges.</p><div class="actions"><a class="btn" href="/teacher/login">Teacher sign in</a><a class="btn secondary" href="/apply">Apply to review</a></div></article></div>
<div class="admin-entry"><div><h3>School or pilot administration</h3><p>Manage student enrollment, teacher approvals and account access.</p></div><a class="btn quiet" href="/admin/login">Administrator sign in</a></div></section>''')


def btn(label, kind='primary'):
    return f'<button type="submit" class="btn {kind}">{e(label)}</button>'


def hidden(name, value):
    return f'<input type="hidden" name="{e(name)}" value="{e(value)}">'


def form(action, body, button, kind='primary'):
    return f'<form method="post" action="{e(action)}">{body}<div class="form-actions">{btn(button,kind)}</div></form>'


def logout():
    return form('/logout','','Sign out','secondary')


def input_field(name,label,maxlen,placeholder='',kind='text'):
    return f'<label for="{e(name)}">{e(label)}</label><input id="{e(name)}" name="{e(name)}" type="{e(kind)}" autocomplete="off" maxlength="{maxlen}" placeholder="{e(placeholder)}" required>'


def select(name,label,options):
    opts=''.join(f'<option value="{e(v)}">{e(t)}</option>' for v,t in options)
    return f'<label for="{e(name)}">{e(label)}</label><select id="{e(name)}" name="{e(name)}" required>{opts}</select>'


def login(role,error=False):
    title='Administrator' if role=='admin' else role.title()
    body=f'<h2>Continue with managed identity</h2><p>Hosted identity will be admitted by Cloudflare Access. This loopback-only rehearsal accepts one-time synthetic identity tickets issued by the local operator.</p>{form("/"+role+"/login",input_field("ticket","One-time identity ticket",43,kind="password"),"Continue as "+title.lower())}'
    return card(title+' sign in','Your assigned application role determines what you can access.',body,error)


def enrollment(error=False):
    fields=input_field('code','Enrollment code · नामांकन कोड',43,kind='password')+input_field('alias','Choose a username · आपले टोपणनाव निवडा',32,'learner-demo')
    fields+='<p class="help">Use 3–32 lowercase letters, digits, hyphens or underscores. Do not use a real name.</p><label class="checkbox"><input type="checkbox" name="confirm" value="yes" required><span>I have administrator permission to use this synthetic enrollment code.</span></label>'
    return card('Student enrollment','Your pilot administrator provides the enrollment code.', '<h2>Join the learning space</h2>'+form('/enroll',fields,'Complete enrollment'),error)


def application(error=False):
    fields=input_field('alias','Choose a reviewer username',32,'reviewer-demo')+select('language','Preferred review language',[('mr',LANG['mr']),('hi',LANG['hi'])])
    fields+='<label class="checkbox"><input type="checkbox" name="attested" value="yes" required><span>I can review Standard 9 STEM content in the selected language. This is a self-attestation, not verified professional credentials.</span></label><div class="notice">Approval grants access to the assigned review queue, not certification of educational qualifications or answers.</div>'
    return card('Teacher registration','An administrator must approve your application and assign your review language.', '<h2>Reviewer application</h2>'+form('/apply',fields,'Submit application'),error)


def badge(status):
    names={'active':'Active','pending':'Pending','suspended':'Suspended','declined':'Declined','revoked':'Revoked','expired':'Expired','exhausted':'Exhausted'}
    return f'<span class="badge {e(status)}">{e(names.get(status,status))}</span>'


def status(principal):
    if principal.role is None:
        return card('Choose your application','Your synthetic identity is admitted but has no assigned role.',
                    '<div class="actions"><a class="btn" href="/enroll">Student enrollment</a><a class="btn secondary" href="/apply">Teacher registration</a></div>'+logout())
    title='Teacher application' if principal.role=='teacher' else 'Student account'
    body=f'<h2>{e(principal.alias)}</h2><div class="status-grid"><div class="status-row"><span>Account status</span>{badge(principal.status)}</div><div class="status-row"><span>Language</span><strong>{e(LANG[principal.language])}</strong></div></div>'
    if principal.status=='active':
        body+=f'<a class="btn" href="/{principal.role}">Open {e(principal.role)} workspace</a>'
    else:
        body+='<div class="notice warning">Access is not active. Contact the pilot administrator; independent educational validation remains pending.</div>'
    return card(title,'Application enrollment and review access are managed by JigyasaPath.',body+logout())


def panel(title,body):
    return f'<section class="panel"><div class="panel-head"><h2>{e(title)}</h2></div>{body}</section>'


def table(title,columns,rows):
    heads=''.join(f'<th scope="col">{e(c)}</th>' for c in columns)
    body=''.join('<tr>'+''.join(f'<td data-label="{e(c)}">{v}</td>' for c,v in zip(columns,row))+'</tr>' for row in rows)
    return f'<div class="table-wrap"><table aria-label="{e(title)}"><thead><tr>{heads}</tr></thead><tbody>{body}</tbody></table></div>' if rows else '<p class="empty">No matching records.</p>'


def date(value):
    return datetime.fromtimestamp(value, timezone.utc).strftime('%d %b %Y %H:%M UTC')


def manage(a):
    if a['status'] not in ('active','suspended'):
        return 'Unavailable'
    return '<form method="get" action="/admin/manage">'+hidden('alias',a['alias'])+btn('Manage','secondary')+'</form>'


def accounts(data,students_only=False):
    rows=[]
    for a in data['accounts']:
        if students_only and (a['role']!='student' or data.get('search','').lower() not in a['alias']
                              or data.get('filter','all') not in ('all',a['status'])):
            continue
        if a['status'] in ('pending','declined'):
            continue
        rows.append([e(a['alias']),e(a['role'].title()), e(LANG[a['language']]),badge(a['status']),manage(a)])
    filters=''
    if students_only:
        opts=''.join(f'<option value="{state}"'+(' selected' if data.get('filter','all')==state else '')+f'>{state.title()}</option>' for state in ('all','active','suspended','revoked'))
        filters=f'<form method="get" action="/admin/students"><div class="filters"><div class="field"><label for="search">Search username</label><input id="search" name="search" maxlength="32" value="{e(data.get("search",""))}"></div><div class="field"><label for="filter">Account status</label><select id="filter" name="filter">{opts}</select></div></div>{btn("Filter students","secondary")}</form>'
    return panel('Enrolled students' if students_only else 'Application accounts',filters+table('Accounts',['Username','Role','Language','Status','Actions'],rows))


def teachers(data):
    rows=[]
    for a in data['accounts']:
        if a['role']!='teacher':
            continue
        action=manage(a)
        if a['status']=='pending':
            action='<form method="get" action="/admin/review">'+hidden('alias',a['alias'])+btn('Review','secondary')+'</form>'
        rows.append([e(a['alias']),e(LANG[a['language']]),badge(a['status']),e(date(a['entered'])),action])
    return panel('Teacher applications',table('Teacher applications',['Username','Language','Status','Submitted','Actions'],rows))+panel('Language isolation','<p class="help">One designated active reviewer per language. Approval authorizes access, never educational certification.</p>')


def codes(data):
    fields=input_field('label','Cohort label',40,'Standard 9 STEM')+select('quota','Maximum enrollments',[(str(n),str(n)) for n in (1,5,10,20)])+select('days','Expires after',[('1','1 day'),('7','7 days')])
    rows=[]
    for c in data['codes']:
        state='revoked' if c['revoked'] else 'expired' if c['expires']<=data['now'] else 'exhausted' if c['used']>=c['quota'] else 'active'
        action='<form method="get" action="/admin/revoke-code">'+hidden('id',c['id'])+btn('Revoke','secondary')+'</form>' if state=='active' else 'Unavailable'
        rows.append([e(c['id'][:6]+'…'+c['id'][-2:]),e(c['label']),f"{c['used']} / {c['quota']}",e(date(c['expires'])),badge(state),action])
    return panel('Create enrollment code',form('/admin/codes',fields,'Generate code'))+panel('Enrollment code inventory',table('Enrollment codes',['Code ID','Cohort','Uses','Expires','Status','Actions'],rows)+'<p class="help">New codes are displayed once; only a masked identifier is retained in the inventory.</p>')


def overview(data):
    active=sum(a['role']=='student' and a['status']=='active' for a in data['accounts'])
    pending=sum(a['role']=='teacher' and a['status']=='pending' for a in data['accounts'])
    valid=sum(not c['revoked'] and c['expires']>data['now'] and c['used']<c['quota'] for c in data['codes'])
    stats=''.join(f'<div class="stat"><span class="stat-label">{e(label)}</span><strong>{n}</strong><a href="/admin/{route}">Manage</a></div>' for label,n,route in [('Active students',active,'students'),('Pending teachers',pending,'teachers'),('Active codes',valid,'codes')])
    reviewers=[]
    for lang in ('mr','hi'):
        a=next((x for x in data['accounts'] if x['language']==lang and x['status']=='active' and x['role']=='teacher'),None)
        reviewers.append([e(LANG[lang]),e(a['alias']) if a else 'No reviewer assigned',badge('active' if a else 'pending')])
    events=[[e(x['event'].replace('_',' ').title()),e(date(x['at']))] for x in data['events']]
    return '<div class="stats">'+stats+'</div><div class="two-col">'+panel('Teacher approval queue',f'<p>{pending} awaiting review.</p><a href="/admin/teachers">View all</a>')+panel('Designated reviewers',table('Reviewers',['Language','Username','Status'],reviewers))+'</div>'+panel('Recent activity',table('Recent activity',['Event','Time'],events))


def identity():
    return panel('Identity configuration','<div class="details"><div class="detail"><span>Identity admission</span><strong>Cloudflare Access (planned)</strong></div><div class="detail"><span>Protected domain</span><strong>learn.jigyasapath.org</strong></div><div class="detail"><span>Environment</span><strong>Local synthetic POC</strong></div><div class="detail"><span>Application roles</span><strong>Student · Teacher · Admin</strong></div></div><div class="notice warning">Hosted authentication is not enabled. One-time operator-issued local identity tickets only.</div>')+panel('Access boundary','<p>Provider admission and application authorization are distinct. Every protected request checks active role and language on the server.</p>')


def admin_view(key,data):
    nav=''.join(f'<a href="/admin/{route}"'+(' aria-current="page"' if route==key else '')+f'>{e(label)}</a>' for route,label in NAV.items())
    content={'overview':overview,'students':lambda d:accounts(d,True),'teachers':teachers,'codes':codes,'accounts':accounts,'identity':lambda d:identity()}[key](data)
    name='Administration' if key=='overview' else NAV[key]
    return shell(name,f'<div class="workspace"><aside class="sidebar" aria-label="Administration"><h2>Administrator workspace</h2><nav aria-label="Administration navigation">{nav}</nav><hr>{logout()}</aside><section class="admin-content"><div class="admin-heading"><div><h1>{e(name)}</h1><p class="lead">Manage private enrollment and language-specific reviewer access.</p></div></div>{content}</section></div>')


def review_application(a):
    fields=hidden('alias',a['alias'])+select('language','Assigned review language',[(a['language'],LANG[a['language']]),*( [(l,LANG[l]) for l in ('mr','hi') if l!=a['language']] )])+select('decision','Decision',[('approve','Approve reviewer'),('decline','Decline application')])
    return card('Review teacher application',a['alias']+' requested '+LANG[a['language']],'<p>Confirm the assigned language. Competence is self-attested, not verified.</p>'+form('/admin/review',fields,'Confirm decision'))


def manage_account(a):
    options=[('suspend','Suspend access')] if a['status']=='active' else [('restore','Restore access')]
    options += [('reset','Require sign-in again'),('revoke','Revoke account permanently')]
    return card('Manage application access',a['alias']+' · '+a['role']+' · '+a['status'],form('/admin/manage',hidden('alias',a['alias'])+select('action','Account action',options),'Confirm account action'))


def revoke_confirmation(code_id):
    return card('Revoke enrollment code','Existing students remain enrolled.',form('/admin/revoke-code',hidden('id',code_id),'Confirm revoke','danger'))


def generated(code):
    return card('Enrollment code generated','Copy this one-time display now. Do not record real identities or share outside the synthetic pilot.',f'<div class="notice success"><strong class="code">{e(code)}</strong></div><a class="btn secondary" href="/admin/codes">Return to enrollment codes</a>')
