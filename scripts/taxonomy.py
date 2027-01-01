import re
# stage -> [(task, regex)] ; order = priority
I='Role intake and job ads';S='Sourcing and talent mapping';C='Screening and shortlisting';O='Outreach and candidate messages';V='Interviews and assessment';F='Offers, pay and onboarding';E_='Employer brand and marketing';A='Recruiting analytics and reporting';G='Agency and client work';L='Compliance and AI rules';H='Wider HR and people'
K='Setup and helpers'
T=[
(K,'Setup, guides and routing',r'^(help|setup|set up|start|router|welcome|config|settings?|install|update|menu|index|getting started|quickstart|connect tools|status|new skill|empezar|ask viy|faq|hire|recruit|recruiter)$|setup$|^setup|skill (creator|builder|map|index|finder)|mapa de skills|company (context|hiring bar)|connect (tools|your)|^init|workspace|orchestrat|\bcli\b|connector|agency profile|house rules'),
(G,'Winning clients',r'hiring signal|signal scan|buying signal|distress signal|client (search|outreach|prospect|acquisition|pitch|proposal|launch|finder)|win clients?|\bbd\b|business development|cold (email|call)|prospect(ing|s)?\b|lead (gen|list|enrich|screen)|leads?\b|pitch deck|sales (call|deck|pipeline)|discovery call|spec candidate|mpc\b'),
(G,'Managing clients and placements',r'client|submittal|submission|placement|fee (agreement|negotiat)|invoice|timesheet|job order|redeploy|bill rate|staffing|agency|temp worker|contractor|backdoor|guarantee'),
(L,'AI hiring rules and bias',r'^ai (selection|validity|reliab|claims|input|model|dynamic|extending|personnel)|bias|adverse impact|ai (hiring|act|governance|policy|disclosure|audit|vendor)|hiring notice|four.?fifths|algorithmic'),
(L,'Data privacy',r'gdpr|privacy|data (retention|protection|subject|deletion)|redact|consent|anonymi|desensiti|pii\b'),
(F,'Offers and closing',r'\boffers?\b|closing|counter.?offer|offer letter|acceptance|resign(ation)? (prep|coach)|pre.?clos'),
(F,'Onboarding',r'onboard|first (30|60|90|week|day|month)|30.?60.?90|90.?day|pre.?board|probation|new (hire|starter|joiner)|induction'),
(V,'Reference and background checks',r'reference.?(check|call)|references?$|background check|right.?to.?work|i.?9\b|credential'),
(V,'Debriefs and hiring decisions',r'debrief|decision|hiring committee|calibrat|panel (feedback|summary)|finalist|synthesi'),
(V,'Scorecards and scoring',r'score.?card|scoring|rubric|rating|evaluation form|evidence form|anchored'),
(V,'Work samples and tests',r'work.?sample|test.?task|take.?home|case study|coding (test|challenge)|live.?coding|assessment (cent|design)|psychometric|situational|simulation|role.?play|exercise|assignment|cognitive|job analysis'),
(V,'Interview notes and transcripts',r'transcript|interview (notes|summary|recording|analysis|feedback|report|review)|notes.?taker'),
(V,'Interview scheduling',r'schedul|calendar|book(ing)? interview'),
(V,'Interview guides and questions',r'interview|question|competenc|screen (call|script)|phone screen'),
(O,'Rejections and candidate feedback',r'reject|decline|candidate feedback|regret|turn.?down|feedback note'),
(E_,'Employer brand and careers pages',r'employer.?brand|careers? (page|site|portal)|\bevp\b|employee value|talent brand|glassdoor|recruitment marketing|employee (story|stories|spotlight|advocacy)'),
(E_,'LinkedIn and social posts',r'^li |linkedin (post|profile|content|headline|about|carousel|banner)|social (media|post)|content (calendar|plan)|poster|newsletter|\bposts?\b(?!.*job)|hook'),
(I,'Job descriptions and ads',r'\bjds?\b|job.?(desc|post|ad\b|ads\b|spec|advert)|vacanc|job seller|job listing|inclusive language|careers ad'),
(I,'Role intake and hiring plans',r'intake|kick.?off|requisition|role (brief|design|profile|requirement|definition|scoping|calibrat)|hiring (plan|brief|strategy|process)|job (profile|requirement|order)|\bicp\b|persona|success profile|must.?have|hiring manager|\breqs?\b'),
(S,'Boolean and X-ray search',r'boolean|x.?ray|search string|\bstring'),
(S,'Talent market research',r'talent (map|market|intel|landscape|pool|radar)|market (map|research|intel|scan|pulse|insight)|labou?r market|supply|competitor|org.?(chart|map)|company research|feeder|target compan'),
(S,'Finding candidates',r'sourc|headhunt|candidate (search|find|discover|map)|find (people|candidates|talent)|people search|talent (search|scout|hunt|find)|linkedin|github|boss|zhipin|maimai|liepin|rediscover|enrich|recruiter (search|lite)|referr'),
(C,'Resume parsing and summaries',r'(resume|\bcv\b|profile) (pars|format|summar|extract|process|normal|writer|review)|candidate (summary|brief|profile|card|report|dossier|research|intel)|fake candidate|fraud|verify'),
(C,'Screening and shortlists',r'screen|resume|\bcv\b|shortlist|applicant|application|triage|rank|candidate (match|fit|evaluat|compar|score|assess|review)|match|fit (assess|score)|inbound'),
(O,'Outreach and follow-ups',r'outreach|inmail|message|email|follow.?up|sequence|reply|replies|nurture|\bdm\b|re.?engag|candidate (update|comm|experience|nurture|engagement|pitch)|write to'),
(A,'Hiring funnel and pipeline',r'funnel|pipeline|time.?to.?(fill|hire)|source of hire|stalled|bottleneck|candidate track|tracker|\bats\b|recruit(ing|ment) (metric|analytic|report|dashboard|kpi|ops)|hiring (metric|report|dashboard|velocity|forecast)|quality of hire|retrospective'),
(F,'Pay and benefits',r'salary|compensation|\bcomp\b|\bpay\b|total rewards|benefit|equity|stock option|pay (band|range)|wage|bonus'),
(H,'Diversity and inclusion',r'divers|inclusi|\bdei\b|representation|gender|belonging'),
(H,'Payroll, time and leave',r'payroll|leave|attendance|time.?off|overtime|absence|timekeep|\btax\b|insurance|pto\b|shift|roster'),
(H,'Performance and feedback',r'performance|appraisal|\bpip\b|\bkpi|okr|360|goal|1.?on.?1|one.?on.?one|recognition|improvement plan'),
(H,'Learning and development',r'learn|training|develop|coach|mentor|upskill|career(?!s)|skills? (gap|matrix|map|taxonomy|inventory|framework)|leadership|course|workshop'),
(H,'Engagement and retention',r'engagement|retention|attrition|flight risk|turnover|survey|exit|culture|wellbeing|burnout|hr risk|stay interview|pulse|morale'),
(H,'Workforce planning and org design',r'workforce|headcount|org(anisation|anization)?.?design|succession|span of|nine.?box|9.?box|restructur|reorg|people strategy|capacity'),
(L,'Employment law',r'employment law|labou?r law|complian|\blegal|\blaws?\b|regulat|\beeo|tribunal|works council|policy|handbook|contract'),
(H,'Employee relations',r'grievance|disciplin|investigat|employee relations|conflict|harass|terminat|offboard|redundan|layoff|dismiss|accommodat|difficult conversation'),
(A,'Dashboards and people reports',r'dashboard|report|analytic|metric|scorecard|forecast|scorer|csv|excel'),
(S,'Finding candidates',r'candidate|talent|recruit'),
(H,'General HR support',r'.')]
T=[(a,b,re.compile(c,re.I)) for a,b,c in T]
STAGES=[I,S,C,O,V,F,E_,A,G,L,H,K]
def classify(name,desc,repo=''):
    n=re.sub(r'[-_/]+',' ',name).lower();d=re.split(r'(?<=[.!?;])\s',desc)[0][:130].lower()
    hr=re.sub(r'^(hr|ta|recruit(er|ing)?) ','',n)
    for a,b,c in T[:-3]:
        if c.search(hr): return a,b
    for a,b,c in T:
        if c.search(d): return a,b
def tidy(d):
    d=re.sub(r'^Use this (?:skill )?(when|for|to)',r'Use \1',d)
    d=re.split(r'\s*(?:\bUse (?:this |it |when|for|whenever|alongside|if|before|after|to )|\bTriggers?\b|\bActivate|\bInvoke|\bRun (?:it|this) |\bAlso use|\bUse\b (?:as|in|at) )',d)[0].strip(' ,;:-—') or d
    if len(d)>230:
        p=[m.end() for m in re.finditer(r'[.!?](?=\s|$)',d[:230])]
        d=d[:p[-1]] if p and p[-1]>70 else d[:225].rsplit(' ',1)[0].rstrip(',;:( ')+'…'
    return d[:1].upper()+d[1:]
AC={'jd':'JD','hr':'HR','cv':'CV','icp':'ICP','ai':'AI','ta':'TA','ats':'ATS','kpi':'KPI','okr':'OKR','bd':'BD','evp':'EVP','gdpr':'GDPR','li':'LinkedIn','linkedin':'LinkedIn','github':'GitHub','pip':'PIP','dei':'DEI','roi':'ROI','eeo':'EEO','uk':'UK','us':'US','inmail':'InMail','pto':'PTO','sop':'SOP','crm':'CRM','hm':'HM','boss':'BOSS','cvs':'CVs','jds':'JDs','hrbp':'HRBP','xray':'X-ray','faq':'FAQ','ceo':'CEO','cli':'CLI','api':'API','pii':'PII','q&a':'Q&A'}
def title(n):
    if re.search(r'[A-Z ]',n) and '-' not in n and '_' not in n: return n
    w=re.sub(r'[-_]+',' ',n).split()
    w=[AC.get(x.lower(),x) for x in w]
    return ' '.join(x if i or x in AC.values() else x[:1].upper()+x[1:] for i,x in enumerate(w)) or n

REL=re.compile(r'recruit|talent|hiring|\bhir(e|es|ed)\b|candidate|interview|resume|\bcvs?\b|\bhr\b|human resource|employee|workforce|headcount|job (desc|post|ad|order|spec|offer)|\bjds?\b|staffing|onboard|payroll|sourc(er|ing)|people (ops|team|analytic|strateg|leader)|applicant|boolean|x-?ray|compensation|salary|engagement|performance (review|manage|improve)|employer|manager|\bteam|labou?r|workplace|scorecard|offer|outreach|inmail|linkedin|client|placement|恶',re.I)
BADN=re.compile(r'code|codebase|agent.?(lifecycle|creator)|gsc|ga4|seo\b|story.?bank|cover.?letter|runway|competitive.analysis|job.?(search|hunt|seek|track)|apply|unit.?test|pull.?request|deploy|lint|debug|refactor|marketplace|telegram|perf.?lag|security.?audit|default.?stack',re.I)
SEEK=re.compile(r'job.?seek|your (own )?(resume|cv|job search|story bank)|apply(ing)? (to|for) (a |the )?(job|role)|for applicants|tailor (a|your|the) (resume|cv)|cover letter',re.I)
def relevant(n,d): return bool(REL.search(n.replace('-',' ')+' '+d)) and not BADN.search(n) and not SEEK.search(d)
ES=re.compile(r'\b(una?|los|las|del|que|con|para|der|die|und|dos|uma|do|da|por|según|est|les|des)\b')
