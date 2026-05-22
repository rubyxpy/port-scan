#!/usr/bin/env python3
import socket
import sys
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import ipaddress


def scan_port(host, port, timeout=1):
    """Scan a single port on the given host."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((host, port))
        sock.close()
        return port if result == 0 else None
    except socket.error:
        return None


def get_service_name(port):
    """Get common service name for a port."""
    try:
        return socket.getservbyport(port)
    except OSError:
        return "unknown"


def scan_ports(host, port_range, timeout=1, max_workers=100):
    """Scan multiple ports concurrently."""
    open_ports = []
    start_port, end_port = port_range
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(scan_port, host, port, timeout): port 
                   for port in range(start_port, end_port + 1)}
        
        for future in as_completed(futures):
            result = future.result()
            if result:
                open_ports.append(result)
    
    return sorted(open_ports)


def main():
    parser = argparse.ArgumentParser(description="Fast port scanner")
    parser.add_argument("host", help="Target host (IP or hostname)")
    parser.add_argument("-p", "--ports", default="1-1024", 
                        help="Port range (e.g., 1-1024 or 80,443,8080)")
    parser.add_argument("-t", "--timeout", type=float, default=1.0,
                        help="Connection timeout in seconds")
    parser.add_argument("-w", "--workers", type=int, default=100,
                        help="Number of concurrent workers")
    
    args = parser.parse_args()
    
    try:
        ip = socket.gethostbyname(args.host)
    except socket.gaierror:
        print(f"Error: Cannot resolve hostname {args.host}", file=sys.stderr)
        sys.exit(1)
    
    if "-" in args.ports:
        start, end = map(int, args.ports.split("-"))
        port_range = (start, end)
    else:
        ports = [int(p) for p in args.ports.split(",")]
        port_range = (min(ports), max(ports))
    
    print(f"Scanning {args.host} ({ip})...")
    print(f"Port range: {port_range[0]}-{port_range[1]}\n")
    
    open_ports = scan_ports(ip, port_range, args.timeout, args.workers)
    
    if open_ports:
        print(f"Found {len(open_ports)} open port(s):\n")
        for port in open_ports:
            service = get_service_name(port)
            print(f"  {port:5d}/tcp  open  {service}")
    else:
        print("No open ports found.")


if __name__ == "__main__":
    main()