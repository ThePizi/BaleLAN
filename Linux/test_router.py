"""Run with unshare -Urn python3 -B test_router.py only."""
import socket
from router import run, GUARD, TUN, AP
assert socket.if_nameindex()==[(1,'lo')]
run('nft','-f','-',data=GUARD)
for name in (AP,TUN,'uplink'):
    run('ip','link','add',name,'type','dummy')
    run('ip','link','set',name,'up')
run('ip','addr','add','192.168.247.1/24','dev',AP)
run('ip','addr','add','10.8.0.2/24','dev',TUN)
run('ip','route','add','default','dev','uplink')
run('ip','route','add','default','dev',TUN,'table','42471')
run('ip','rule','add','priority','10471','iif',AP,'lookup','42471')
run('ip','rule','add','priority','10472','iif',AP,'unreachable')
assert TUN in run('ip','route','get','1.1.1.1','from','192.168.247.10','iif',AP)
assert 'uplink' in run('ip','route','get','1.1.1.1')
run('ip','link','del',TUN)
assert 'oifname != "bale-c0" drop' in run('nft','list','table','inet','balelan')
import subprocess
assert subprocess.run(['ip','route','get','1.1.1.1','from','192.168.247.10','iif',AP],stderr=subprocess.DEVNULL).returncode != 0
assert 'uplink' in run('ip','route','get','1.1.1.1')
