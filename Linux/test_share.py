import asyncio, ipaddress
from balelan import Share, guests, LOCAL

async def test():
    addr = ipaddress.ip_interface('192.168.0.2/24')
    assert guests(addr,'192.168.0.3, 192.168.0.4') == {'192.168.0.3','192.168.0.4'}
    for bad in ['','192.168.1.1','192.168.0.2','192.168.0.255','0.0.0.0']:
        try:
            guests(addr,bad)
        except ValueError:
            continue
        raise AssertionError(bad)
    async def echo(r,w):
        while data := await r.read(1024):
            w.write(data)
        w.close()
    backend = await asyncio.start_server(echo,LOCAL,0)
    relay = Share()
    await relay.start(LOCAL,{LOCAL},backend.sockets[0].getsockname()[1],0)
    port = relay.server.sockets[0].getsockname()[1]
    r,w = await asyncio.open_connection(LOCAL,port,local_addr=('127.0.0.2',0))
    assert await r.read()==b''
    w.close()
    r,w = await asyncio.open_connection(LOCAL,port)
    w.write(b'\x05\x01\x00')
    assert await r.readexactly(3)==b'\x05\x01\x00'
    relay.stop()
    assert await r.read()==b''
    w.close()
    assert not relay.active
    backend.close()
    try:
        await asyncio.open_connection(LOCAL,port)
    except ConnectionRefusedError:
        return
    raise AssertionError('listener still open')

asyncio.run(asyncio.wait_for(test(),5))
