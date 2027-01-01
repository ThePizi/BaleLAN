#!/usr/bin/python3 -I
"""One privileged session. Only the verified client receives CAP_NET_ADMIN."""
import contextlib, hashlib, os, pathlib, pwd, re, secrets, select, signal, subprocess, sys, tempfile, time

os.environ.update(PATH='/usr/sbin:/usr/bin:/sbin:/bin', LC_ALL='C')
AP='balewifi0'
TUN='bale-c0'
WIFI='wlp61s0'
NET='192.168.247.0/24'
DIGEST='bd52ec8416b42766de2d34dd3b311e4d8bf9fafed86a1f792d90a6205a3ac910'
GUARD=f'''
create table inet balelan
table inet balelan {{
 chain input {{
  type filter hook input priority -100; policy accept;
  iifname "{AP}" udp sport 68 udp dport 67 accept
  iifname "{AP}" drop
 }}
 chain forward {{
  type filter hook forward priority -100; policy accept;
  iifname "{AP}" meta nfproto != ipv4 drop
  iifname "{AP}" ip saddr != {NET} drop
  iifname "{AP}" oifname != "{TUN}" drop
  oifname "{AP}" iifname != "{TUN}" drop
  oifname "{AP}" ct state != {{ established, related }} drop
 }}
 chain nat {{
  type nat hook postrouting priority 90; policy accept;
  iifname "{AP}" oifname "{TUN}" ip saddr {NET} masquerade
 }}
}}
'''

def run(*args, data=None):
    return subprocess.run(args,input=data or '',text=True,stdout=subprocess.PIPE,check=True,timeout=25).stdout

def stop(p):
    if p.poll() is None:
        p.terminate()
        try:
            p.wait(4)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()

def check_network():
    if pathlib.Path('/proc/sys/net/ipv4/ip_forward').read_text().strip()!='1':
        raise ValueError('IPv4 forwarding is off. No system settings changed.')
    if run('ip','-4','route','show','table','all','exact',NET).strip():
        raise ValueError('Hotspot subnet already in use.')
    if any(pathlib.Path('/sys/class/net',dev).exists() for dev in (TUN,AP)):
        raise ValueError('Router interfaces already in use.')
    channel=re.search(r'channel (\d+) \((\d+) MHz',run('iw','dev',WIFI,'info'))
    if not channel or int(channel[2])>=5925:
        raise ValueError('Connect to 2.4 or 5 GHz Wi-Fi first.')
    return channel[1], 'bg' if int(channel[2])<3000 else 'a'

def hotspot(stack,channel,band):
    def change(cmd,undo):
        run(*cmd)
        stack.callback(run,*undo)
    run('nft','-f','-',data=GUARD)
    def cleanup_guard():
        if not pathlib.Path('/sys/class/net',AP).exists():
            run('nft','delete','table','inet','balelan')
    stack.callback(cleanup_guard)
    change(['iw','dev',WIFI,'interface','add',AP,'type','__ap'],['iw','dev',AP,'del'])
    change(['ip','route','add','default','dev',TUN,'table','42471'],['ip','route','del','default','dev',TUN,'table','42471'])
    fallback=['priority','10472','iif',AP,'unreachable']
    change(['ip','rule','add',*fallback],['ip','rule','del',*fallback])
    rule=['priority','10471','iif',AP,'lookup','42471']
    change(['ip','rule','add',*rule],['ip','rule','del',*rule])
    for incoming,outgoing in [(AP,TUN),(TUN,AP)]:
        args=['FORWARD','-i',incoming,'-o',outgoing,'-j','ACCEPT']
        change(['iptables','-w','3','-I',*args],['iptables','-w','3','-D',*args])
    key=secrets.token_urlsafe(15)
    profile='BaleLAN-'+secrets.token_hex(5)
    # Read the passphrase from a private file instead of exposing it in ps.
    with tempfile.NamedTemporaryFile(mode='w') as secret:
        secret.write('802-11-wireless-security.psk:'+key+'\n')
        secret.flush()
        change(['nmcli','connection','add','save','no','type','wifi','ifname',AP,'con-name',profile,
                'ssid','BaleLAN','autoconnect','no','wifi.mode','ap','wifi.band',band,'wifi.channel',channel,
                'wifi-sec.key-mgmt','wpa-psk','wifi-sec.proto','rsn','wifi-sec.psk-flags','2',
                'ipv4.method','manual','ipv4.addresses','192.168.247.1/24','ipv4.never-default','yes',
                'ipv6.method','disabled'],['nmcli','connection','delete',profile])
        run('nmcli','-w','15','connection','up',profile,'ifname',AP,'passwd-file',secret.name)
    dhcp=subprocess.Popen(['dnsmasq','--keep-in-foreground','--conf-file=/dev/null','--port=0','--bind-interfaces',
        '--interface='+AP,'--except-interface=lo','--dhcp-leasefile=/dev/null','--dhcp-range=192.168.247.10,192.168.247.180,1h',
        '--dhcp-option=3,192.168.247.1','--dhcp-option=6,1.1.1.1,9.9.9.9','--dhcp-option=26,1400'],
        stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL)
    stack.callback(stop,dhcp)
    time.sleep(.4)
    if dhcp.poll() is not None:
        raise ValueError('Hotspot DHCP failed.')
    print('Wi-Fi: BaleLAN    Password: '+key,flush=True)
    return dhcp

def main():
    uid=int(os.environ['PKEXEC_UID'])
    user=pwd.getpwuid(uid)
    port=int(sys.argv[1])
    if not uid or not 1024<=port<=65535:
        raise ValueError('Invalid session')
    os.umask(0o077)
    channel,band=check_network()
    if not sys.stdin.isatty() and select.select([sys.stdin],[],[],0)[0]:
        return
    with contextlib.ExitStack() as stack:
        directory=stack.enter_context(tempfile.TemporaryDirectory(dir='/run'))
        binary=pathlib.Path(directory,'client')
        content=pathlib.Path(__file__).with_name('bale-vpn').read_bytes()
        if hashlib.sha256(content).hexdigest()!=DIGEST:
            raise ValueError('Unexpected backend digest')
        binary.write_bytes(content)
        binary.chmod(0o755)
        os.chmod(directory,0o711)
        client=subprocess.Popen(['setpriv','--reuid',str(uid),'--regid',str(user.pw_gid),'--clear-groups',
            '--inh-caps=+net_admin','--ambient-caps=+net_admin','--no-new-privs',str(binary),
            '--config-dir',user.pw_dir+'/.config/balelan','--port',str(port),'client','--client-tun'],
            stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
            env={'HOME':user.pw_dir,'PATH':os.environ['PATH']})
        stack.callback(stop,client)
        dhcp=None
        while client.poll() is None:
            if select.select([sys.stdin],[],[],.4)[0]:
                command=sys.stdin.readline()
                if not command:
                    return
                if command=='start\n' and not dhcp:
                    if '10.8.0.2/24' not in run('ip','-4','addr','show','dev',TUN):
                        raise ValueError('BaleVPN TUN unavailable.')
                    dhcp=hotspot(stack,channel,band)
            if dhcp and (dhcp.poll() is not None or not pathlib.Path('/sys/class/net',TUN).exists()):
                raise ValueError('Tunnel or DHCP stopped.')
        raise ValueError('BaleVPN exited.')

if __name__=='__main__':
    signal.signal(signal.SIGTERM,lambda *_:sys.exit(0))
    try:
        main()
    except (OSError,ValueError,subprocess.SubprocessError) as exc:
        print('Router stopped: '+str(exc),flush=True)
        sys.exit(1)
