# BaleLAN

Independent Linux, Windows and Android companions for [BaleVPN 2.1.2](https://github.com/kookoo1sabzy/BaleVPN/releases/tag/v2.1.2). This repository contains the companion source. Download upstream clients separately.

**Experimental preview.** Live routing, leak protection and device compatibility have not been verified. Read [the safety notes](SAFETY.txt) first. The upstream SOCKS listener can accept unauthenticated connections on every IPv4 interface. A guest allowlist on a separate port does not restrict that listener. Keep it behind a firewall and use only trusted networks.

## Platforms

- [Linux](Linux/README.md) includes a GTK launcher and an experimental hotspot helper. Save the upstream headless Linux x86-64 binary as `Linux/bale-vpn`, check its digest against the release, then run `chmod +x Linux/bale-vpn`. Start with `python3 Linux/balelan.py`. Router mode uses elevated privileges and assumes a Wi-Fi interface named `wlp61s0`. Review the helper before use.
- [Windows](Windows/SETUP.txt) provides a desktop launcher and experimental adapter setup. Internet Connection Sharing requires manual configuration.
- [Android](Android/SETUP.txt) generates a guest profile for sing-box. Joining a hotspot alone does not ensure VPN routing.

See [build instructions](BUILD.txt) and the [upstream license](BaleVPN-LICENSE.txt). Keep private signing material and account data outside the repository.
