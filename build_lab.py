from xml.etree import ElementTree as ET
from pathlib import Path
from pkt_core import Lab

XX = 19
NET = f"192.168.{XX}"

R1_CFG = [
    "hostname R1",
    "interface FastEthernet0/0",
    f" ip address {NET}.1 255.255.255.128",
    f" ip helper-address {NET}.242",
    " no shutdown",
    "interface FastEthernet1/0",
    f" ip address {NET}.193 255.255.255.224",
    f" ip helper-address {NET}.242",
    " no shutdown",
    "interface FastEthernet0/1",
    f" ip address {NET}.249 255.255.255.252",
    " no shutdown",
    f"ip route {NET}.128 255.255.255.192 {NET}.250",
    f"ip route {NET}.224 255.255.255.240 {NET}.250",
    f"ip route {NET}.240 255.255.255.248 {NET}.250",
    f"ip route {NET}.252 255.255.255.252 {NET}.250",
    "end",
]

R2_CFG = [
    "hostname R2",
    "interface FastEthernet0/0",
    f" ip address {NET}.250 255.255.255.252",
    " no shutdown",
    "interface FastEthernet1/0",
    f" ip address {NET}.241 255.255.255.248",
    " no shutdown",
    "interface FastEthernet0/1",
    f" ip address {NET}.253 255.255.255.252",
    " no shutdown",
    f"ip route {NET}.0 255.255.255.128 {NET}.249",
    f"ip route {NET}.192 255.255.255.224 {NET}.249",
    f"ip route {NET}.128 255.255.255.192 {NET}.254",
    f"ip route {NET}.224 255.255.255.240 {NET}.254",
    "end",
]

R3_CFG = [
    "hostname R3",
    "interface FastEthernet0/0",
    f" ip address {NET}.129 255.255.255.192",
    f" ip helper-address {NET}.242",
    " no shutdown",
    "interface FastEthernet1/0",
    f" ip address {NET}.225 255.255.255.240",
    f" ip helper-address {NET}.242",
    " no shutdown",
    "interface FastEthernet0/1",
    f" ip address {NET}.254 255.255.255.252",
    " no shutdown",
    f"ip route {NET}.0 255.255.255.128 {NET}.253",
    f"ip route {NET}.192 255.255.255.224 {NET}.253",
    f"ip route {NET}.240 255.255.255.248 {NET}.253",
    f"ip route {NET}.248 255.255.255.252 {NET}.253",
    "end",
]

SWITCHES = ["SW1", "SW2", "SW3", "SW4", "SW5"]

POOLS = [
    ("Sales", f"{NET}.0", "255.255.255.128", f"{NET}.1", f"{NET}.2", f"{NET}.101", "100"),
    ("IT", f"{NET}.192", "255.255.255.224", f"{NET}.193", f"{NET}.194", f"{NET}.218", "25"),
    ("Marketing", f"{NET}.128", "255.255.255.192", f"{NET}.129", f"{NET}.130", f"{NET}.179", "50"),
    ("HR", f"{NET}.224", "255.255.255.240", f"{NET}.225", f"{NET}.226", f"{NET}.237", "12"),
]

PAGE = """<html>
<body>
<table border="1">
<tr><td>Student ID</td><td>Full name</td><td>Contribution (%)</td></tr>
<tr><td>25127224</td><td>Châu Hòa Phát</td><td>34</td></tr>
<tr><td>25127327</td><td>Huỳnh Nguyễn Thế Hiển</td><td>33</td></tr>
<tr><td>25127478</td><td>Đỗ Nguyễn Nhật Quang</td><td>33</td></tr>
</table>
</body>
</html>"""


def child(parent, tag, text=None):
    e = parent.find(tag)
    if e is None:
        e = ET.SubElement(parent, tag)
    if text is not None:
        e.text = text
    return e


def device_element(lab, name):
    for d in lab.devs.findall("DEVICE"):
        if d.findtext("ENGINE/NAME") == name:
            return d
    raise KeyError(name)


def set_port(dev, ip, mask, gateway, dns=None, dhcp=False):
    port = dev.find(".//PORT")
    child(port, "IP", ip)
    child(port, "SUBNET", mask)
    child(port, "PORT_GATEWAY", gateway)
    child(port, "PORT_DNS", dns or "")
    child(port, "PORT_DHCP_ENABLE", "true" if dhcp else "false")


lab = Lab()


def nm_1fe_tx_module():
    base = ET.fromstring(lab.modules["NM-4A/S"])
    module = base.find("MODULE")
    child(module, "TYPE", "eNetworkModule")
    child(module, "MODEL", "NM-1FE-TX")
    for port in list(module.findall("PORT")):
        module.remove(port)
    fe_port = ET.fromstring(lab.modules["PT-ROUTER-NM-1CFE"]).find("MODULE/PORT")
    for tag in ("MACADDRESS", "BIA"):
        for e in fe_port.iter(tag):
            e.text = lab._next_mac()
    child(fe_port, "POWER", "true")
    child(fe_port, "FULLDUPLEX", "true")
    module.append(fe_port)
    return module


def install_router_nm(dev):
    eng = dev.find("ENGINE")
    target = None
    for sl in eng.iter("SLOT"):
        if sl.findtext("TYPE") == "eNetworkModule" and sl.find("MODULE") is None:
            target = sl
            break
    if target is None:
        raise RuntimeError("no empty network module slot")
    target.append(nm_1fe_tx_module())


r1 = lab.add_device("2811", "R1", 300, 300, ios_config=R1_CFG)
r2 = lab.add_device("2811", "R2", 600, 300, ios_config=R2_CFG)
r3 = lab.add_device("2811", "R3", 900, 300, ios_config=R3_CFG)

for name in ("R1", "R2", "R3"):
    install_router_nm(device_element(lab, name))

sw1 = lab.add_device("2960-24TT", "SW1", 200, 150, ios_config=["hostname SW1"])
sw2 = lab.add_device("2960-24TT", "SW2", 200, 500, ios_config=["hostname SW2"])
sw3 = lab.add_device("2960-24TT", "SW3", 1000, 150, ios_config=["hostname SW3"])
sw4 = lab.add_device("2960-24TT", "SW4", 1000, 500, ios_config=["hostname SW4"])
sw5 = lab.add_device("2960-24TT", "SW5", 600, 500, ios_config=["hostname SW5"])

pc_s1 = lab.add_device("PC-PT", "PC-S1", 100, 60)
pc_s2 = lab.add_device("PC-PT", "PC-S2", 280, 60)
pc_it1 = lab.add_device("PC-PT", "PC-IT1", 200, 640)
pc_m1 = lab.add_device("PC-PT", "PC-M1", 930, 60)
pc_m2 = lab.add_device("PC-PT", "PC-M2", 1110, 60)
pc_hr1 = lab.add_device("PC-PT", "PC-HR1", 1000, 640)

dhcp_dns = lab.add_device("Server-PT", "DHCP-DNS", 520, 640,
                          pc_ip=(f"{NET}.242", "255.255.255.248", f"{NET}.241"))
web = lab.add_device("Server-PT", "WEB", 700, 640,
                     pc_ip=(f"{NET}.243", "255.255.255.248", f"{NET}.241"))

lab.link(r1, "FastEthernet0/0", sw1, "FastEthernet0/24")
lab.link(r1, "FastEthernet1/0", sw2, "FastEthernet0/24")
lab.link(r1, "FastEthernet0/1", r2, "FastEthernet0/0")
lab.link(r2, "FastEthernet0/1", r3, "FastEthernet0/1")
lab.link(r2, "FastEthernet1/0", sw5, "FastEthernet0/24")
lab.link(r3, "FastEthernet0/0", sw3, "FastEthernet0/24")
lab.link(r3, "FastEthernet1/0", sw4, "FastEthernet0/24")
lab.link(sw1, "FastEthernet0/1", pc_s1, "FastEthernet0")
lab.link(sw1, "FastEthernet0/2", pc_s2, "FastEthernet0")
lab.link(sw2, "FastEthernet0/1", pc_it1, "FastEthernet0")
lab.link(sw5, "FastEthernet0/1", dhcp_dns, "FastEthernet0")
lab.link(sw5, "FastEthernet0/2", web, "FastEthernet0")
lab.link(sw3, "FastEthernet0/1", pc_m1, "FastEthernet0")
lab.link(sw3, "FastEthernet0/2", pc_m2, "FastEthernet0")
lab.link(sw4, "FastEthernet0/1", pc_hr1, "FastEthernet0")

for pc in ("PC-S1", "PC-S2", "PC-IT1", "PC-M1", "PC-M2", "PC-HR1"):
    set_port(device_element(lab, pc), "", "", "", dhcp=True)

dns_dev = device_element(lab, "DHCP-DNS")
set_port(dns_dev, f"{NET}.242", "255.255.255.248", f"{NET}.241", f"{NET}.242")
child(dns_dev.find("ENGINE"), "GATEWAY", f"{NET}.241")
dns_client = dns_dev.find("ENGINE/DNS_CLIENT")
if dns_client is not None:
    child(dns_client, "SERVER_IP", f"{NET}.242")

dns_server = dns_dev.find("ENGINE/DNS_SERVER")
child(dns_server, "ENABLED", "1")
db = child(dns_server, "NAMESERVER-DATABASE")
record = ET.SubElement(db, "RESOURCE-RECORD")
child(record, "TYPE", "A")
child(record, "NAME", f"www.nhom{XX}.lab")
child(record, "TTL", "0")
child(record, "IPADDRESS", f"{NET}.243")

dhcp_servers = dns_dev.find("ENGINE/DHCP_SERVERS")
for e in list(dhcp_servers):
    dhcp_servers.remove(e)
assoc = ET.SubElement(dhcp_servers, "ASSOCIATED_PORTS")
assoc_port = ET.SubElement(assoc, "ASSOCIATED_PORT")
child(assoc_port, "NAME", "FastEthernet0")
dhcp_server = ET.SubElement(assoc_port, "DHCP_SERVER")
child(dhcp_server, "ENABLED", "1")
pools_el = ET.SubElement(dhcp_server, "POOLS")
for name, network, mask, gateway, start, end, users in POOLS:
    pool = ET.SubElement(pools_el, "POOL")
    child(pool, "NAME", name)
    child(pool, "NETWORK", network)
    child(pool, "MASK", mask)
    child(pool, "DEFAULT_ROUTER", gateway)
    child(pool, "TFTP_ADDRESS", "0.0.0.0")
    child(pool, "START_IP", start)
    child(pool, "END_IP", end)
    child(pool, "DNS_SERVER", f"{NET}.242")
    child(pool, "MAX_USERS", users)
    ET.SubElement(pool, "DHCP_POOL_LEASES")
ET.SubElement(dhcp_server, "DHCP_RESERVATIONS")

web_dev = device_element(lab, "WEB")
set_port(web_dev, f"{NET}.243", "255.255.255.248", f"{NET}.241", f"{NET}.242")
child(web_dev.find("ENGINE"), "GATEWAY", f"{NET}.241")
web_dns_client = web_dev.find("ENGINE/DNS_CLIENT")
if web_dns_client is not None:
    child(web_dns_client, "SERVER_IP", f"{NET}.242")

child(dns_dev.find("ENGINE/HTTP_SERVER"), "ENABLED", "0")
web_dns = web_dev.find("ENGINE/DNS_SERVER")
child(web_dns, "ENABLED", "0")
for e in list(web_dns.find("NAMESERVER-DATABASE")):
    web_dns.find("NAMESERVER-DATABASE").remove(e)
web_dhcp = web_dev.find("ENGINE/DHCP_SERVERS")
for ap in list(web_dhcp.find("ASSOCIATED_PORTS")):
    web_dhcp.find("ASSOCIATED_PORTS").remove(ap)

for dev in (dns_dev, web_dev):
    http = dev.find("ENGINE/HTTP_SERVER")
    if http is not None and dev is web_dev:
        child(http, "ENABLED", "1")
    ftp = dev.find("ENGINE/FTP_SERVER")
    if ftp is not None:
        child(ftp, "ENABLED", "0")
        for acct in list(ftp.iter("ACCOUNT")):
            for parent in ftp.iter():
                if acct in list(parent):
                    parent.remove(acct)
    acs = dev.find("ENGINE/ACS_SERVER")
    if acs is not None:
        child(acs, "ENABLED", "0")
        for tag in ("USER", "CLIENT"):
            for e in list(acs.iter(tag)):
                for parent in acs.iter():
                    if e in list(parent):
                        parent.remove(e)
                        break
    email = dev.find("ENGINE/EMAIL_SERVER")
    if email is not None:
        child(email, "SMTP_ENABLED", "0")
        child(email, "POP3_ENABLED", "0")
    for top in dev.iter("FILE"):
        if top.findtext("NAME") != "http:":
            continue
        files = top.find("FILES")
        if files is None:
            continue
        for f in files.findall("FILE"):
            if f.findtext("NAME") == "index.html":
                content = f.find("FILE_CONTENT")
                if content is None:
                    content = ET.SubElement(f, "FILE_CONTENT")
                child(content, "TEXT", PAGE)

def clear_router_ports(dev):
    for p in dev.iter("PORT"):
        child(p, "IP", "")
        child(p, "SUBNET", "")
        child(p, "PORT_GATEWAY", "")
        child(p, "PORT_DNS", "")
        child(p, "PORT_DHCP_ENABLE", "false")


for name in ("R1", "R2", "R3"):
    clear_router_ports(device_element(lab, name))

router_ids = {r1, r2, r3}
links = lab.net.find("LINKS")
for L in links.findall("LINK"):
    cab = L.find("CABLE")
    if cab is not None and cab.findtext("FROM") in router_ids and cab.findtext("TO") in router_ids:
        child(cab, "TYPE", "eCrossOver")

out = Path(__file__).resolve().parent / "Config" / "Lab.pkt"
out.parent.mkdir(parents=True, exist_ok=True)
lab.save(out)
for name, cfg in (("R1", R1_CFG), ("R2", R2_CFG), ("R3", R3_CFG)):
    (out.parent / f"{name}.txt").write_text("\n".join(cfg) + "\n", encoding="utf-8")
print(f"wrote {out} ({lab.device_count} devices, {lab.link_count} links)")
