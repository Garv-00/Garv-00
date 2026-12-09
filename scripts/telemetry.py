import os,json,urllib.request,datetime, pathlib
q='''query($login:String!){user(login:$login){repositories(ownerAffiliations:OWNER,privacy:PUBLIC){totalCount} followers{totalCount} contributionsCollection{totalCommitContributions totalPullRequestContributions contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}'''
r=urllib.request.Request('https://api.github.com/graphql',data=json.dumps({'query':q,'variables':{'login':os.environ['GITHUB_ACTOR_NAME']}}).encode(),headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Content-Type':'application/json','User-Agent':'nexus-telemetry'})
with urllib.request.urlopen(r) as f: result=json.load(f)
if result.get('errors'): raise RuntimeError(result['errors'])
u=result['data']['user']; c=u['contributionsCollection']; cal=c['contributionCalendar']; weeks=cal['weeks'][-16:]; vals=[sum(d['contributionCount'] for d in w['contributionDays']) for w in weeks]; peak=max(1,*vals)
s=['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="330" viewBox="0 0 900 330"><rect width="900" height="330" rx="12" fill="#070d15" stroke="#28505b"/><g font-family="monospace"><text x="28" y="34" fill="#5af5da" font-size="15">NEXUS / GITHUB TELEMETRY</text><text x="872" y="34" text-anchor="end" fill="#79a9b6" font-size="11">PUBLIC DATA / '+datetime.date.today().isoformat()+'</text>']
for i,(label,value) in enumerate([('CONTRIBUTIONS',cal['totalContributions']),('COMMITS',c['totalCommitContributions']),('PULL REQUESTS',c['totalPullRequestContributions']),('PUBLIC REPOS',u['repositories']['totalCount'])]):
 x=28+i*214;s.append(f'<rect x="{x}" y="52" width="202" height="78" rx="5" fill="#101e2b" stroke="#28505b"/><text x="{x+12}" y="73" fill="#94a3b8" font-size="11">{label}</text><text x="{x+12}" y="110" fill="#5af5da" font-size="30">{value}</text>')
s.append('<text x="28" y="157" fill="#79a9b6" font-size="12">CONTRIBUTIONS / LAST 16 WEEKS</text>')
for i,v in enumerate(vals):
 x=40+i*52; h=100*v/peak;s.append(f'<rect x="{x}" y="175" width="34" height="100" rx="3" fill="#101e2b"/><rect x="{x}" y="{275-h}" width="34" height="{h}" rx="3" fill="#5af5da"/><text x="{x+17}" y="{max(170,269-h)}" text-anchor="middle" fill="#94a3b8" font-size="10">{v}</text>')
s.append('<path d="M28 290H872" stroke="#28505b"/><text x="28" y="312" fill="#79a9b6" font-size="11">SOURCE: GITHUB GRAPHQL / DAILY REFRESH</text></g></svg>')
p=pathlib.Path('assets/telemetry.svg');p.parent.mkdir(exist_ok=True);p.write_text(''.join(s))
