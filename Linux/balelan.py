#!/usr/bin/python3
import asyncio, ipaddress, json, os, socket, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOCAL = '127.0.0.1'
PORT = 1081
PRIVATE = [ipaddress.ip_network(x) for x in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')]

def networks():
    data = json.loads(subprocess.check_output(['ip','-j','-4','addr','show','up']))
    for dev in data:
        for a in dev['addr_info']:
            addr = ipaddress.ip_interface(f"{a['local']}/{a['prefixlen']}")
            if any(addr.network.subnet_of(n) for n in PRIVATE):
                yield dev['ifname'], addr

def guests(addr, value):
    ips = {ipaddress.IPv4Address(x.strip()) for x in value.split(',')}
    net = addr.network
    if any(x not in net or x in (addr.ip, net.network_address, net.broadcast_address) for x in ips):
        raise ValueError('Enter other device addresses on the selected subnet.')
    return {str(x) for x in ips}

async def copy(reader, writer):
    while data := await reader.read(65536):
        writer.write(data)
        await writer.drain()
    writer.write_eof()

class Share:
    def __init__(self):
        self.active = set()
        self.server = None

    async def start(self, host, allowed, target, port=PORT):
        self.allowed, self.target = allowed, target
        self.server = await asyncio.start_server(self.forward, host, port)

    def stop(self):
        if self.server:
            self.server.close()
            self.server = None
        for task in list(self.active):
            task.cancel()

    async def forward(self, reader, writer):
        if not self.server or writer.get_extra_info('peername')[0] not in self.allowed or len(self.active)>=128:
            writer.close()
            return
        task = asyncio.current_task()
        self.active.add(task)
        upstream = None
        jobs = []
        try:
            response, upstream = await asyncio.wait_for(asyncio.open_connection(LOCAL,self.target),3)
            jobs = [asyncio.create_task(copy(reader,upstream)),asyncio.create_task(copy(response,writer))]
            await asyncio.gather(*jobs)
        except (OSError, RuntimeError):
            pass
        finally:
            for job in jobs:
                job.cancel()
            if upstream:
                upstream.close()
            writer.close()
            self.active.discard(task)

def main():
    import gi
    gi.require_version('Gtk','3.0')
    gi.require_version('WebKit2','4.1')
    from gi.repository import Gtk, GLib, WebKit2
    os.umask(0o077)
    config = Path.home()/'.config'/'balelan'
    config.mkdir(parents=True,exist_ok=True,mode=0o700)
    loop = asyncio.new_event_loop()
    router = "--router" in sys.argv
    win = Gtk.Window(title='BaleVPN • LAN sharing')
    win.set_default_size(900,740)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=8,margin=12)
    win.add(box)
    row = Gtk.Box(spacing=8)
    box.add(row)
    net = Gtk.ComboBoxText()
    devices = Gtk.Entry(placeholder_text='Allowed device IPs, comma separated')
    share = Gtk.Button(label='Start sharing')
    refresh = Gtk.Button(label='Refresh')
    for widget in (net,refresh,devices,share):
        row.pack_start(widget,widget==devices,widget==devices,0)
    note = Gtk.Label(xalign=0,selectable=True,wrap=True)
    box.add(note)
    view = WebKit2.WebView.new_with_context(WebKit2.WebContext.new_ephemeral())
    box.pack_start(view,True,True,0)
    choices = []
    relay = Share()
    def reload(*_):
        net.remove_all()
        choices.clear()
        try:
            choices.extend(networks())
            for name,addr in choices:
                net.append_text(f'{name} · {addr}')
            net.set_active(0)
            note.set_text('Sharing off • Use only on trusted Wi-Fi. IP addresses can be impersonated.' if choices else 'No private IPv4 interface. Join Wi-Fi and refresh.')
        except (OSError,subprocess.SubprocessError) as e:
            note.set_text(str(e))
    reload()
    refresh.connect('clicked',reload)
    with socket.socket() as sock:
        sock.bind((LOCAL,0))
        port = sock.getsockname()[1]
    url = f'http://{LOCAL}:{port}/'
    requested = False
    if router:
        win.set_title('BaleVPN Router')
        for w in (net,refresh,devices):
            w.set_no_show_all(True)
        share.set_label('Start hotspot')
        note.set_text('Connect to a BaleVPN server first. Starting Wi-Fi may briefly interrupt your uplink.')
        proc = subprocess.Popen(['pkexec',ROOT/'router.py',str(port)],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        def receive(pipe,condition):
            line = pipe.readline()
            if line:
                note.set_text(line.decode(errors='replace').strip())
            return bool(line)
        GLib.io_add_watch(proc.stdout,GLib.PRIORITY_DEFAULT,GLib.IO_IN | GLib.IO_HUP,receive)
    else:
        proc = subprocess.Popen([ROOT/'bale-vpn','--config-dir',config,'--port',str(port),'client'],cwd=config,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    def stop(message):
        relay.stop()
        for w in (net,refresh,devices):
            w.set_sensitive(True)
        share.set_label('Start sharing')
        note.set_text(message)
    def toggle(*_):
        nonlocal requested
        if router:
            if requested:
                win.destroy()
            elif not ready:
                note.set_text('Connect to a BaleVPN server before starting the hotspot.')
            elif proc.poll() is None:
                proc.stdin.write(b'start\n')
                proc.stdin.flush()
                requested = True
                share.set_label('Stop router and exit')
                note.set_text('Starting private Wi-Fi…')
            return
        if relay.server:
            stop('Sharing off')
            return
        try:
            if not ready or not choices:
                raise ValueError('Connect to a BaleVPN server and select a private network first.')
            name,addr = choices[net.get_active()]
            if (name,addr) not in networks():
                raise ValueError('Network changed. Refresh first.')
            ips = guests(addr,devices.get_text())
            loop.run_until_complete(relay.start(str(addr.ip),ips,ready))
            for w in (net,refresh,devices):
                w.set_sensitive(False)
            share.set_label('Stop sharing')
            note.set_text(f'SOCKS5   {addr.ip} : {PORT}   •   Enable proxy DNS on each device. Stop before changing networks.')
        except (ValueError,OSError,subprocess.SubprocessError) as e:
            stop(str(e))
    share.connect('clicked',toggle)
    ready = None
    loaded = False
    async def monitor():
        nonlocal ready,loaded
        while proc.poll() is None:
            ready_now = None
            try:
                async with asyncio.timeout(2):
                    reader,writer = await asyncio.open_connection(LOCAL,port)
                    try:
                        writer.write(f'GET /state HTTP/1.0\r\nHost: {LOCAL}:{port}\r\n\r\n'.encode())
                        state = json.loads((await reader.read()).split(b'\r\n\r\n',1)[1])
                    finally:
                        writer.close()
                    if not loaded:
                        view.load_uri(url)
                        loaded = True
                    if state.get('clientActivated') and state.get('clientRoomReady'):
                        ready_now = state.get('socks5Port')
            except (OSError,ValueError,IndexError):
                pass
            ready = ready_now
            if router and requested and not ready:
                proc.stdin.close()
                note.set_text('Tunnel unavailable. Stopping hotspot.')
                break
            if relay.server:
                try:
                    if ready != relay.target or choices[net.get_active()] not in networks():
                        stop('Sharing stopped • connection or interface changed')
                except (OSError,subprocess.SubprocessError):
                    stop('Sharing stopped • network unavailable')
            await asyncio.sleep(1)
        if router:
            if not note.get_text().startswith('Router stopped:'):
                note.set_text('Router stopped. Check authorization and Wi-Fi, then reopen.')
        else:
            stop('BaleVPN exited. Close and reopen the app.')
        share.set_sensitive(False)
    loop.create_task(monitor())
    def tick():
        loop.call_soon(loop.stop)
        loop.run_forever()
        return True
    GLib.timeout_add(8,tick)
    win.connect('destroy',Gtk.main_quit)
    win.show_all()
    if '--smoke' in sys.argv:
        GLib.timeout_add_seconds(5,lambda: win.destroy())
    try:
        Gtk.main()
        if '--smoke' in sys.argv:
            assert loaded and view.get_title(), 'Embedded UI failed'
    finally:
        relay.stop()
        for task in asyncio.all_tasks(loop):
            task.cancel()
        loop.run_until_complete(asyncio.gather(*asyncio.all_tasks(loop),return_exceptions=True))
        loop.close()
        if router:
            proc.stdin.close()
        else:
            proc.terminate()
            try:
                proc.wait(3)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()

if __name__=='__main__':
    main()
