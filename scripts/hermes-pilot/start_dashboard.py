"""Start the official dashboard with an administrator UID and loopback host port."""
import json,os,subprocess
from pathlib import Path

ROOT=Path('/srv/hermes-pilot')
ETC=Path('/etc/hermes-pilot')
NAME='hermes-dashboard'

def main():
    if os.geteuid()!=0:raise RuntimeError('root required')
    credentials=ETC/'credentials.env'
    if credentials.stat().st_mode&0o077:raise RuntimeError('private env permissions required')
    values=dict(line.split('=',1) for line in credentials.read_text().splitlines() if '=' in line)
    if not values.get('HERMES_DASHBOARD_OAUTH_CLIENT_ID','').startswith('agent:'):
        raise RuntimeError('registered OAuth client required')
    if values.get('HERMES_DASHBOARD_PUBLIC_URL')!='https://sm.briconbric.com':
        raise RuntimeError('expected public URL required')
    if subprocess.run(['docker','inspect',NAME],capture_output=True).returncode==0:
        raise RuntimeError('dashboard exists; inspect it before replacement')
    config=ROOT/'policy/config.yaml'
    if config.stat().st_uid!=10001:raise RuntimeError('administrator must own config')
    image=json.loads((ROOT/'screen-image.json').read_text())['image_id']
    gmail_runtime=ROOT/'approved-skills/.gmail-runtime'
    gmail_mount=['--mount',f'type=bind,src={gmail_runtime},dst=/opt/data/skills/.gmail-runtime,readonly'] if gmail_runtime.is_dir() else []
    edge_dir = ROOT / 'edge-sandbox'
    edge_files = ('seccomp.json', 'edge-sandboxed.sh', 'edge-browser-managed.yaml')
    if not all((edge_dir / item).is_file() for item in edge_files):
        raise RuntimeError('Missing Edge sandbox deployment files')
    edge_args = [
        '--security-opt', f'seccomp={edge_dir / "seccomp.json"}',
        '--env', 'PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH=/opt/pilot/edge-sandboxed',
        '--mount', f'type=bind,src={edge_dir / "edge-sandboxed.sh"},dst=/opt/pilot/edge-sandboxed,readonly',
        '--mount', f'type=bind,src={edge_dir / "edge-browser-managed.yaml"},dst=/etc/hermes/config.yaml,readonly',
    ]
    reconnect_dir = ROOT / 'edge-cdp-reconnect'
    reconnect_args = []
    for module in ('browser_launcher.py', 'browser_use_cli.py'):
        path = reconnect_dir / module
        if not path.is_file():
            raise RuntimeError(f'Missing Edge CDP reconnect module: {module}')
        reconnect_args.extend([
            '--mount', f'type=bind,src={path},dst=/opt/hermes/tools/{module},readonly',
        ])
    args=['docker','run','-d','--name',NAME,'--hostname','springmonkey-hermes',
          '--label','org.springmonkey.pilot=hermes-dashboard',
          '--restart','unless-stopped','--init','--user','10001:10000','--cap-drop','ALL',
          '--security-opt','no-new-privileges:true','--cpus','1.5','--memory','3g',
          '--memory-swap','3g','--pids-limit','512','--shm-size','512m','--publish','127.0.0.1:9119:8080',
          '--env-file',str(credentials),'--env','HOME=/opt/data',
          '--env','XDG_RUNTIME_DIR=/tmp/hermes-admin-runtime',
          '--env','HERMES_WRITE_SAFE_ROOT=/workspace',
          '--env','HERMES_DASHBOARD_FILES_ROOT=/workspace',
          '--mount','type=bind,src='+str(ROOT/'data')+',dst=/opt/data',
          '--mount','type=bind,src='+str(ROOT/'policy')+',dst=/opt/policy',
          '--mount','type=bind,src='+str(ROOT/'webapp-ingress.conf')+',dst=/opt/pilot/webapp-ingress.conf,readonly',
          '--mount','type=bind,src='+str(ROOT/'data/skill-bundles')+',dst=/opt/data/skill-bundles',
          '--mount','type=bind,src='+str(ROOT/'workspace')+',dst=/workspace',
          '--mount','type=bind,src='+str(ROOT/'approved-skills')+',dst=/opt/data/skills',
          *gmail_mount, *edge_args, *reconnect_args,
          '--mount','type=bind,src='+str(ETC/'AGENTS.md')+',dst=/workspace/AGENTS.md,readonly',
          '--log-opt','max-size=10m','--log-opt','max-file=3','--entrypoint','/bin/sh',image,
          '-c','set -eu; umask 007; mkdir -p "$XDG_RUNTIME_DIR"; /opt/hermes/.venv/bin/hermes webapp --skip-build --no-open >/dev/null; /usr/sbin/nginx -e /dev/stderr -c /opt/pilot/webapp-ingress.conf; exec /opt/hermes/.venv/bin/hermes dashboard --host 0.0.0.0 --port 9119 --skip-build --no-open']
    subprocess.run(args,check=True,capture_output=True)
    if subprocess.run(['docker','network','inspect','hermes-steam-private'],capture_output=True).returncode==0:
        subprocess.run(['docker','network','connect','--gw-priority','-1','hermes-steam-private',NAME],check=True)
    print(json.dumps({'dashboard_started':True,'host_bind':'127.0.0.1:9119',
                      'uid':10001,'agent_uid':10000,'public_url':values['HERMES_DASHBOARD_PUBLIC_URL'],
                      'image_id':image,'oauth_client_configured':True}))

if __name__=='__main__':main()
