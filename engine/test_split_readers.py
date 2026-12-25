"""Read-only validation of remaining consumers; no satellite calls."""
import ast,hashlib,json,math,pathlib,subprocess,tempfile,threading,http.server,functools
from playwright.sync_api import sync_playwright,expect
root=pathlib.Path.cwd()
m=(root/'engine/DeltaX-Master-Cooperatives.json').read_bytes();g=(root/'engine/DeltaX-Master-Geometries.json').read_bytes()
rows=[r for r in json.loads(m) if r.get('entity_type')!='monitoring_site'];geometry=json.loads(g)['cooperatives'];expected={r['id']:r['name'] for r in rows}
base='https://raw.githubusercontent.com/CarlosVargasM/DeltaX-MRV/main/engine/'
def clone(name,path,branch='main'):
    subprocess.run(['git','clone','--depth','1','--branch',branch,'--quiet','https://github.com/CarlosVargasM/DeltaX-'+name+'.git',str(path)],check=True,timeout=90)
class Response:
    def __init__(self,content):self.content=content
    def raise_for_status(self):pass
    def json(self):return json.loads(self.content)
class Requests:
    def get(self,url,timeout):
        assert url in (base+'DeltaX-Master-Cooperatives.json',base+'DeltaX-Master-Geometries.json')
        return Response(g if 'Geometries' in url else m)
with tempfile.TemporaryDirectory() as tmp:
    d=pathlib.Path(tmp)/'earth'
    clone('EarthEngine',d)
    tree=ast.parse((d/'cfd/run_geographic_pilot.py').read_text())
    parts=[x for x in tree.body if (isinstance(x,ast.FunctionDef) and x.name=='master_reference') or (isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id in ('MASTER_URL','COOPERATIVE_ID') for t in x.targets))]
    ns={'requests':Requests(),'hashlib':hashlib,'math':math}
    exec(compile(ast.Module(body=parts,type_ignores=[]),'<earthengine-reader>','exec'),ns)
    for ident in expected:
        ns['COOPERATIVE_ID']=ident
        lat,lon,digest=ns['master_reference']()
        assert [lat,lon]==[geometry[ident]['reference']['lat'],geometry[ident]['reference']['lon']]
        assert digest==hashlib.sha256(m).hexdigest()
print('EARTHENGINE_READERS_OK',len(expected),flush=True)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
with tempfile.TemporaryDirectory() as tmp:
    d=pathlib.Path(tmp)/'food'
    clone('SocialImpact',d)
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(d/'modules/food-security/site')))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(channel='chrome',headless=True,args=['--no-sandbox'])
            page=browser.new_page()
            page.route(base+'DeltaX-Master-Cooperatives.json',lambda route:route.fulfill(body=m,content_type='application/json'))
            page.route(base+'DeltaX-Master-Geometries.json',lambda route:route.fulfill(body=g,content_type='application/json'))
            page.goto('http://127.0.0.1:'+str(server.server_port)+'/demo.html',wait_until='domcontentloaded')
            expect(page.locator('#territory option')).to_have_count(len(expected)+1,timeout=60000)
            actual=page.locator('#territory option').evaluate_all('(opts)=>Object.fromEntries(opts.filter(o=>o.value).map(o=>[JSON.parse(o.value)[0],o.textContent]))')
            assert actual==expected
            expect(page.locator('#territory-map circle')).to_have_count(len(expected))
            for name in expected.values():
                page.locator('#territory').select_option(label=name)
                expect(page.locator('#territory-meta')).to_contain_text(name)
            browser.close()
    finally:server.shutdown();server.server_close()
print('FOODSECURITY_READERS_OK',len(expected),flush=True)
# SQL loader from both actual MRV branches with the staged files.
import os,runpy
os.environ['DELTAX_MASTER_COOPERATIVES_PATH']=str(root/'engine/DeltaX-Master-Cooperatives.json')
os.environ['DELTAX_MASTER_GEOMETRIES_PATH']=str(root/'engine/DeltaX-Master-Geometries.json')
for branch in ('terminal-bloomberg-territorial','mrv-superficies-territoriales'):
    with tempfile.TemporaryDirectory() as tmp:
        d=pathlib.Path(tmp)/'mrv';clone('MRV',d,branch)
        loaded=runpy.run_path(str(d/'engine/cooperative_master.py'))['load_cooperatives']()
        assert len(loaded)==25 and all(r['reference']==geometry[r['id']]['reference'] for r in loaded)
print('MRV_SQL_LOADERS_OK 50',flush=True)
(root/'split-readers-validation.json').write_text(json.dumps({'EarthEngine':25,'FoodSecurity':25,'MRV_SQL':50},indent=2))
