"""Network helpers shared by Buspro setup and config flows."""

import ipaddress
import socket


def local_ip_for_gateway(host, port):
    """Return the local IPv4 address selected for the gateway route."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as route_socket:
        route_socket.connect((host, port))
        return route_socket.getsockname()[0]


def gateway_source_ips(host, broadcast_addresses=()):
    """Return the IPs whose telegrams belong to the gateway at ``host``.

    ``None`` means "accept every sender": the gateway is addressed by a
    broadcast or multicast address (so its replies can come from any device
    on the LAN), or the host cannot be resolved. ``broadcast_addresses`` are
    the directed broadcast addresses of the local networks.
    """
    try:
        ip = ipaddress.IPv4Address(socket.gethostbyname(host))
    except (OSError, ValueError):
        return None
    if (
        ip.is_multicast
        or ip.is_unspecified
        or ip == ipaddress.IPv4Address("255.255.255.255")
        or str(ip) in set(broadcast_addresses)
        # Directed broadcast on a network we could not see (/24 or wider).
        or str(ip).endswith(".255")
    ):
        return None
    return {str(ip)}


def broadcast_addresses_of(adapters):
    """Directed broadcast addresses of Home Assistant network adapters."""
    result = set()
    for adapter in adapters or ():
        for ipv4 in adapter.get("ipv4", ()) or ():
            try:
                network = ipaddress.IPv4Network(
                    f"{ipv4['address']}/{ipv4['network_prefix']}", strict=False
                )
            except (KeyError, ValueError):
                continue
            if network.prefixlen < 31:
                result.add(str(network.broadcast_address))
    return result
