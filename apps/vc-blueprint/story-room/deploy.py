#!/usr/bin/env python3
"""Deploy only the planning website. No Higgsfield/media jobs."""
from pathlib import Path
import subprocess,json,secrets,hashlib,re,os
root=Path(__file__).resolve().parent
os.chdir(root)
cli=next(iter((Path.home()/'.npm/_npx').glob('*/node_modules/wrangler/bin/wrangler.js')),None)
if not cli: raise SystemExit('Wrangler not found. Install Wrangler v4 before deploying.')
def run(*args,capture=False,input=None):
    return subprocess.run(['node',str(cli),*args],check=True,text=True,input=input,stdout=subprocess.PIPE if capture else None).stdout
subprocess.run(['python3','build.py'],check=True)
run('whoami')
config=json.loads((root/'wrangler.jsonc').read_text())
if config['d1_databases'][0]['database_id']=='REPLACE_AFTER_CREATE':
    listing=json.loads(run('d1','list','--json',capture=True))
    found=next((d for d in listing if d['name']=='reroute-story-room-notes'),None)
    if found:
        config['d1_databases'][0]['database_id']=found['uuid']
        (root/'wrangler.jsonc').write_text(json.dumps(config,indent=2)+'\n')
    else:
        run('d1','create','reroute-story-room-notes','--binding','NOTES','--update-config')
        # Wrangler may rewrite JSONC; subsequent CLI calls read the updated config.
run('d1','execute','reroute-story-room-notes','--remote','--file','schema.sql')
private=root/'.private';private.mkdir(mode=0o700,exist_ok=True)
keyfile=private/'invitation-key'
if not keyfile.exists():
    fd=os.open(keyfile,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    with os.fdopen(fd,'w') as f:f.write(secrets.token_hex(32))
key=keyfile.read_text().strip()
output=run('deploy',capture=True)
print(output)
run('secret','put','REVIEW_KEY_HASH',input=hashlib.sha256(key.encode()).hexdigest()+'\n')
urls=re.findall(r'https://[a-zA-Z0-9.-]+\.workers\.dev',output)
if urls:
    link=urls[-1]+'/v2/#key='+key
    target=private/'review-link.txt';target.write_text(link+'\n');target.chmod(0o600)
    print('Private review link saved to '+str(target))
else:print('Deployment completed; inspect Wrangler output for the URL.')
