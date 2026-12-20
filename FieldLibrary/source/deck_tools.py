"""Small read-only device tools. Also runs as a restricted SSH stdio provider."""
import ast
import json
import math
import operator
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys


def text(path, maximum=160):
    try:return Path(path).read_text().strip()[:maximum]
    except OSError:return None


def device_status():
    memory={}
    for line in Path('/proc/meminfo').read_text().splitlines():
        key, value=line.split(':',1)
        if key in ('MemTotal','MemAvailable','SwapTotal','SwapFree'):
            memory[key+'_MiB']=round(int(value.strip().split()[0])/1024)
    disk=shutil.disk_usage(Path.home())
    batteries=[]
    for p in Path('/sys/class/power_supply').glob('*'):
        if text(p/'type')=='Battery':
            batteries.append({'name':p.name,'percent':text(p/'capacity'),'status':text(p/'status')})
    return {'hostname':socket.gethostname(),'machine':os.uname().machine,
            'uptime_seconds':round(float(Path('/proc/uptime').read_text().split()[0])),
            'load_average':list(os.getloadavg()),'memory':memory,
            'home_disk_GiB':{'total':round(disk.total/2**30,1),'free':round(disk.free/2**30,1)},
            'batteries':batteries}


def radio_inventory():
    interfaces=[]
    for p in sorted(Path('/sys/class/net').glob('*')):
        if p.name=='lo':continue
        driver=p/'device/driver'
        interfaces.append({'interface':p.name,'state':text(p/'operstate'),
            'wireless':(p/'wireless').exists() or (p/'phy80211').exists(),
            'driver':driver.resolve().name if driver.exists() else None})
    devices=[];buses=[]
    for p in sorted(Path('/sys/bus/usb/devices').glob('*')):
        vendor=text(p/'idVendor');product=text(p/'idProduct')
        if vendor and product:
            item={'usb_id':vendor+':'+product,'manufacturer':text(p/'manufacturer'),
                  'product':text(p/'product'),'speed_Mbps':text(p/'speed')}
            (buses if p.name.startswith('usb') else devices).append(item)
    return {'wireless_interfaces':[i for i in interfaces if i['wireless']][:32],
            'other_interfaces':[i for i in interfaces if not i['wireless']][:32],
            'usb_devices':devices[:32],'usb_root_buses':buses[:16],
            'note':'usb_devices lists enumerated accessories, not root controllers. Empty means no USB accessories enumerated. Root bus speeds are not proof of an accessory link speed. Other interfaces are not Wi-Fi. No scans or configuration changes.'}


def calculate(expression):
    if not isinstance(expression,str) or not 0<len(expression)<=160:raise ValueError('Expression must be 1–160 characters.')
    tree=ast.parse(expression,mode='eval')
    if sum(1 for _ in ast.walk(tree))>48:raise ValueError('Expression too complex.')
    binary={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,
            ast.Div:operator.truediv,ast.FloorDiv:operator.floordiv,ast.Mod:operator.mod,ast.Pow:operator.pow}
    def visit(node):
        if isinstance(node,ast.Constant) and type(node.value) in (int,float):value=node.value
        elif isinstance(node,ast.UnaryOp) and type(node.op) in (ast.UAdd,ast.USub):
            value=visit(node.operand)*(1 if isinstance(node.op,ast.UAdd) else -1)
        elif isinstance(node,ast.BinOp) and type(node.op) in binary:
            left,right=visit(node.left),visit(node.right)
            if isinstance(node.op,ast.Pow) and abs(right)>12:raise ValueError('Exponent too large.')
            value=binary[type(node.op)](left,right)
        else:raise ValueError('Only numeric arithmetic is supported.')
        if type(value) not in (int,float) or not math.isfinite(value) or abs(value)>1e18:
            raise ValueError('Result outside supported range.')
        return value
    return {'expression':expression,'result':visit(tree.body)}


def schema(name,description,properties,required):
    return {'type':'function','function':{'name':name,'description':description,
        'parameters':{'type':'object','properties':properties,'required':required,'additionalProperties':False}}}


TARGET={'type':'string','enum':['phone','pi'],'description':'Device to inspect.'}
TOOLS=[
    schema('device_status','Get live RAM, free storage, battery and uptime for the phone or Pi.',{'target':TARGET},['target']),
    schema('radio_inventory','List Wi-Fi interfaces and enumerated USB accessories. Other interfaces and root buses are separate; they are not Wi-Fi radios or attached accessories.',{'target':TARGET},['target']),
    schema('library_search','Find reference pages in the offline manuals. The app displays titles, page links and quoted excerpts directly. Use Field Library for grounded explanations.',{'query':{'type':'string','maxLength':200}},['query']),
    schema('calculate','Evaluate numeric arithmetic accurately, e.g. 12*3.5. No variables or units.',{'expression':{'type':'string','maxLength':160}},['expression']),
]


def validate(name,args):
    expected={'device_status':{'target'},'radio_inventory':{'target'},'library_search':{'query'},'calculate':{'expression'}}
    if name not in expected or not isinstance(args,dict) or set(args)!=expected[name]:
        raise ValueError('Unknown tool or invalid arguments.')
    if name in ('device_status','radio_inventory') and args['target'] not in ('phone','pi'):
        raise ValueError('Unknown target.')
    if name=='library_search' and (not isinstance(args['query'],str) or not args['query'].strip() or len(args['query'])>200):
        raise ValueError('Search query must be 1–200 characters.')


class Toolset:
    def __init__(self,search,pi_host=None,ssh_dir=None):
        self.search=search;self.pi_hosts=(pi_host,) if pi_host else ('10.78.0.1','192.168.4.67')
        self.ssh_dir=Path(ssh_dir or Path.home()/'.ssh')

    def execute(self,name,args):
        validate(name,args)
        if name=='calculate':return calculate(args['expression'])
        if name=='library_search':return self.search(args['query'])
        if args['target']=='phone':return {'target':'phone',**globals()[name]()}
        command=['ssh','-F','/dev/null','-T','-o','BatchMode=yes','-o','ConnectTimeout=2',
            '-o','ServerAliveInterval=5','-o','ServerAliveCountMax=1','-o','IdentitiesOnly=yes',
            '-o','StrictHostKeyChecking=yes','-o','HostKeyAlias=deck-pi',
            '-o','UserKnownHostsFile='+str(self.ssh_dir/'deck_known_hosts'),
            '-i',str(self.ssh_dir/'deck_pi')]
        for host in self.pi_hosts:
            try:
                result=subprocess.run(command+['pi4@'+host,'deck-tool'],input=json.dumps({'name':name}).encode(),
                    stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=15,check=False)
            except (OSError,subprocess.TimeoutExpired):continue
            if result.returncode:continue
            if len(result.stdout)>12000:raise RuntimeError('Pi response exceeded size limit.')
            data=json.loads(result.stdout)
            if data.get('error'):raise RuntimeError(data['error'])
            return {'target':'pi',**data,'connection':{'transport':'usb' if host=='10.78.0.1' else 'network','peer':host}}
        raise RuntimeError('Pi tool connection unavailable; check the USB cable or shared LAN.')


def provider():
    """One request per SSH session. Does not execute the SSH original command."""
    try:
        raw=sys.stdin.buffer.readline(2049)
        if not raw or len(raw)>2048:raise ValueError('Invalid request size.')
        request=json.loads(raw)
        if not isinstance(request,dict) or set(request)!={'name'}:raise ValueError('Invalid request.')
        name=request['name']
        if name not in ('device_status','radio_inventory'):raise ValueError('Unknown read-only tool.')
        result=globals()[name]()
    except Exception as exc:result={'error':str(exc)}
    print(json.dumps(result))


if __name__=='__main__':provider()
