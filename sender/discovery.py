import concurrent.futures
import ipaddress
import socket

from protocol import DEFAULT_PORT, device_info


def local_subnets():
    subnets = set()
    candidate_addresses = []
    try:
        candidate_addresses.extend(
            socket.gethostbyname_ex(socket.gethostname())[2]
        )
    except OSError:
        pass
    for family, _, _, _, address in socket.getaddrinfo(
        socket.gethostname(), None, family=socket.AF_INET
    ):
        if family == socket.AF_INET:
            candidate_addresses.append(address[0])
    candidate_addresses.extend(socket.gethostbyname_ex("localhost")[2])
    for address in candidate_addresses:
        ip = ipaddress.ip_address(address)
        if ip.version == 4 and not ip.is_loopback and not ip.is_link_local:
            subnets.add(ipaddress.ip_network("{}/24".format(ip), strict=False))
    return subnets


def discover_devices(on_result=None):
    hosts = set()
    for subnet in local_subnets():
        hosts.update(str(address) for address in subnet.hosts())
    devices = []

    def probe(host):
        try:
            info = device_info(host, timeout=0.25)
            if info.get("ok"):
                return host, info
        except OSError:
            pass
        return None

    with concurrent.futures.ThreadPoolExecutor(max_workers=48) as executor:
        for result in executor.map(probe, hosts):
            if result is not None:
                devices.append(result)
                if on_result is not None:
                    on_result(*result)
    return sorted(devices)

