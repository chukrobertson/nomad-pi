"""Small read-only tools for the Raspberry Pi that hosts the Field Library."""
import ast
import math
import operator
import os
from pathlib import Path
import shutil
import socket


def text(path, maximum=160):
    try:return Path(path).read_text().strip()[:maximum]
    except OSError:return None


def memory_status():
    values={}
    for line in Path('/proc/meminfo').read_text().splitlines():
        key,value=line.split(':',1)
        if key in ('MemTotal','MemAvailable','SwapTotal','SwapFree'):
            values[key]=round(int(value.strip().split()[0])/1024)
    return {'total_MiB':values.get('MemTotal'),'available_MiB':values.get('MemAvailable'),
            'swap_total_MiB':values.get('SwapTotal'),'swap_free_MiB':values.get('SwapFree')}


def filesystems():
    result=[]
    for mount in ('/','/srv/nomad'):
        path=Path(mount)
        if not path.is_dir():continue
        try:usage=shutil.disk_usage(path)
        except OSError:continue
        result.append({'mount':mount,'total_GiB':round(usage.total/2**30,1),
                       'free_GiB':round(usage.free/2**30,1)})
    return result


def temperatures():
    result={}
    for zone in sorted(Path('/sys/class/thermal').glob('thermal_zone*')):
        label=text(zone/'type') or zone.name
        raw=text(zone/'temp')
        if raw:
            try:result[label]=round(int(raw)/1000,1)
            except ValueError:pass
    return result


def device_status():
    batteries=[]
    for p in Path('/sys/class/power_supply').glob('*'):
        if text(p/'type')=='Battery':
            batteries.append({'name':p.name,'percent':text(p/'capacity'),'status':text(p/'status')})
    return {'hostname':socket.gethostname(),'machine':os.uname().machine,
            'kernel':os.uname().release,
            'uptime_seconds':round(float(Path('/proc/uptime').read_text().split()[0])),
            'load_average':list(os.getloadavg()),'memory':memory_status(),
            'filesystems':filesystems(),'temperatures_C':temperatures(),'batteries':batteries,
            'note':'Read-only status of the Pi hosting this library.'}


def network_inventory():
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


TOOLS=[
    schema('device_status','Get live RAM, swap, storage, temperature, uptime and load on the Pi hosting the library.',{},[]),
    schema('network_inventory','List network interfaces and enumerated USB accessories on the Pi. Wireless flags come from sysfs; other interfaces and root buses are not Wi-Fi or attached accessories.',{},[]),
    schema('library_search','Find reference pages in the offline manuals. The app displays titles, page links and quoted excerpts directly. Use Field Library for grounded explanations.',{'query':{'type':'string','maxLength':200}},['query']),
    schema('calculate','Evaluate numeric arithmetic accurately, e.g. 12*3.5. No variables or units.',{'expression':{'type':'string','maxLength':160}},['expression']),
]


def validate(name,args):
    expected={'device_status':set(),'network_inventory':set(),'library_search':{'query'},'calculate':{'expression'}}
    if name not in expected or not isinstance(args,dict) or set(args)!=expected[name]:
        raise ValueError('Unknown tool or invalid arguments.')
    if name=='library_search' and (not isinstance(args['query'],str) or not args['query'].strip() or len(args['query'])>200):
        raise ValueError('Search query must be 1–200 characters.')


class Toolset:
    def __init__(self,search):
        self.search=search

    def execute(self,name,args):
        validate(name,args)
        if name=='calculate':return calculate(args['expression'])
        if name=='library_search':return self.search(args['query'])
        return globals()[name]()
