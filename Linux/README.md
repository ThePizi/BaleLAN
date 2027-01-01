# BaleVPN LAN • Linux x86-64

Run ./balelan.py here. Keep the folder in place. Uses Python 3.11+, GTK 3, PyGObject, WebKit2 4.1 and iproute2. No root access required.

1. Your friend runs a BaleVPN server with working internet and approves your account. A regular voice call alone cannot provide a tunnel.
2. Sign in in the embedded window, choose your friend as server and activate the connection. Let BaleVPN manage the call. Wait for SOCKS5 readiness.
3. Select your laptop's Wi-Fi IPv4 interface. Enter each trusted device's current Wi-Fi IPv4 address, separated by commas. Start sharing.
4. On each device set a SOCKS5 proxy in a compatible application. For desktop Firefox use Settings → Network Settings → Settings → Manual proxy configuration. Leave HTTP/HTTPS fields empty. Set SOCKS Host to the laptop address displayed in the app, port 1081, SOCKS v5, and enable DNS via SOCKS v5. An HTTP-only Wi-Fi proxy setting will not work.
5. Check an HTTPS page and confirm the expected exit with your friend. Stop sharing and check a new page fails through the proxy. Restore previous proxy settings when finished. The laptop itself can use 127.0.0.1 and the SOCKS port shown inside BaleVPN.

This shares TCP for configured apps only. UDP, WebRTC, DNS and other traffic may use the normal network. The LAN hop has no added encryption. Use HTTPS. IP allowlisting is not identity authentication. Use trusted networks only and stop before changing Wi-Fi or when guests leave. Shared addresses or DHCP changes can admit the wrong device. Client isolation and firewalls may prevent connections. No firewall rules or routes are modified.

The friend bears exit traffic. Obtain consent. Bale can observe account links and the upstream project warns about missing QUIC peer authentication. Do not assume anonymity. Account data is stored separately in ~/.config/balelan. Closing the window ends the backend but does not log out.

Official backend https://github.com/kookoo1sabzy/BaleVPN/releases/tag/v2.1.2
bale-vpn-headless-linux-x86_64 SHA256 bd52ec8416b42766de2d34dd3b311e4d8bf9fafed86a1f792d90a6205a3ac910
Run python3 -B test_share.py for local relay checks.

## BaleVPN Router — experimental Wi-Fi hotspot

Close BaleVPN LAN first. Run python3 balelan.py --router from this folder. Approve the administrator prompt only for the bundled router.py helper. This starts a separate session with network administration capability for the verified official client. Connect to your friend's BaleVPN server in the window. Click Start hotspot. Join BaleLAN with the displayed temporary password on each guest. Use automatic DHCP and remove manual proxies. Closing the window stops the router. Allow time for cleanup before reopening.

This build targets this laptop's wlp61s0 and requires existing IPv4 forwarding. It adds balewifi0 on the same Wi-Fi channel and uses 192.168.247.0/24, routing table 42471 and BaleVPN's bale-c0 (10.8.0.2/24). Avoid overlapping networks. Temporary rules restrict forwarding to the TUN. Guests receive public DNS addresses through DHCP. IPv6 forwarding is blocked. The laptop's default route stays unchanged. The hotspot password grants access to all guests. Guests may be able to communicate with each other. No devices already on the original Wi-Fi are redirected.

A driver or NetworkManager limitation may prevent concurrent operation or interrupt upstream Wi-Fi. The hotspot has not been verified end to end. Before using sensitive apps, disable cellular fallback on a test phone, check its public IP against the friend's exit and test a fresh request after disconnecting BaleVPN. Phones can automatically switch to other saved Wi-Fi or mobile data. Do not assume anonymity. A forced shutdown can leave temporary networking state until reboot.
