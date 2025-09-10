import socket
import threading
import urllib.parse
import requests
import json
import logging
import psutil
import time
from datetime import datetime
import re
import os
import ssl
import select

class HTTPProxy:
    def __init__(self, host='127.0.0.1', port=8888, log_file='proxy_log.json'):
        self.host = host
        self.port = port
        self.log_file = log_file
        self.blocked_sites = set()
        self.setup_logging()
        self.load_blocked_sites()
        
    def setup_logging(self):
        """Setup logging configuration"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('proxy_debug.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
    def load_blocked_sites(self):
        """Load blocked sites from file"""
        blocked_file = 'blocked_sites.txt'
        if os.path.exists(blocked_file):
            with open(blocked_file, 'r') as f:
                for line in f:
                    site = line.strip()
                    if site and not site.startswith('#'):
                        self.blocked_sites.add(site.lower())
        else:
            # Create default blocked sites file
            default_blocked = [
                '# Add sites to block, one per line',
                '# Example: facebook.com',
                '# Example: *.gambling.com',
                'badsite.com',
                'malware.example.com'
            ]
            with open(blocked_file, 'w') as f:
                f.write('\n'.join(default_blocked))
                
    def get_device_info(self, client_ip):
        """Get device information including MAC address"""
        device_info = {
            'ip': client_ip,
            'mac': None,
            'hostname': None
        }
        
        try:
            # Try to get hostname
            device_info['hostname'] = socket.gethostbyaddr(client_ip)[0]
        except:
            pass
            
        # Try to get MAC address (works for local network)
        if client_ip.startswith('192.168.') or client_ip.startswith('10.') or client_ip.startswith('172.'):
            try:
                # Get network interfaces
                interfaces = psutil.net_if_addrs()
                for interface_name, interface_addresses in interfaces.items():
                    for address in interface_addresses:
                        if address.family == psutil.AF_LINK:  # MAC address
                            device_info['mac'] = address.address
                            break
            except:
                pass
                
        return device_info
    
    def is_site_blocked(self, hostname):
        """Check if a site is in the blocked list"""
        hostname = hostname.lower()
        
        # Direct match
        if hostname in self.blocked_sites:
            return True
            
        # Wildcard match
        for blocked_site in self.blocked_sites:
            if blocked_site.startswith('*.'):
                pattern = blocked_site[2:]  # Remove *.
                if hostname.endswith(pattern):
                    return True
            elif '*' in blocked_site:
                # Convert to regex pattern
                regex_pattern = blocked_site.replace('.', r'\.').replace('*', '.*')
                if re.match(regex_pattern, hostname):
                    return True
                    
        return False
    
    def log_request(self, client_ip, method, url, blocked=False, status_code=None):
        """Log request details to JSON file"""
        device_info = self.get_device_info(client_ip)
        
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'client_ip': client_ip,
            'client_mac': device_info['mac'],
            'hostname': device_info['hostname'],
            'method': method,
            'url': url,
            'blocked': blocked,
            'status_code': status_code
        }
        
        # Append to log file
        try:
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry) + '\n')
        except Exception as e:
            self.logger.error(f"Failed to write log: {e}")
            
        # Also log to console
        status = "BLOCKED" if blocked else "ALLOWED"
        self.logger.info(f"{status} - {client_ip} ({device_info['mac']}) -> {method} {url}")
    
    def send_blocked_response(self, client_socket):
        """Send a blocked response to the client"""
        blocked_html = """
        <html>
        <head><title>Site Blocked</title></head>
        <body>
            <h1>Access Denied</h1>
            <p>This site has been blocked by the proxy administrator.</p>
            <p>If you believe this is an error, please contact your network administrator.</p>
        </body>
        </html>
        """
        
        response = f"""HTTP/1.1 403 Forbidden\r
Content-Type: text/html\r
Content-Length: {len(blocked_html)}\r
Connection: close\r
\r
{blocked_html}"""
        
        try:
            client_socket.send(response.encode('utf-8'))
        except:
            pass
    
    def handle_connect_method(self, client_socket, target_host, target_port):
        """Handle HTTPS CONNECT method with improved connection handling"""
        try:
            # Create connection to target server with timeout
            target_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            target_socket.settimeout(30)  # 30 second timeout
            
            try:
                target_socket.connect((target_host, target_port))
            except Exception as e:
                self.logger.error(f"Failed to connect to {target_host}:{target_port} - {e}")
                error_response = "HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"
                client_socket.send(error_response.encode('utf-8'))
                return
            
            # Send connection established response
            try:
                client_socket.send(b'HTTP/1.1 200 Connection Established\r\n\r\n')
            except Exception as e:
                self.logger.error(f"Failed to send connection established: {e}")
                return
            
            # Set sockets to non-blocking for better handling
            client_socket.setblocking(False)
            target_socket.setblocking(False)
            
            # Start bidirectional data forwarding with proper error handling
            try:
                while True:
                    # Use select to check which sockets are ready
                    ready_to_read, _, error_sockets = select.select([client_socket, target_socket], [], [client_socket, target_socket], 1.0)
                    
                    if error_sockets:
                        break
                        
                    for sock in ready_to_read:
                        try:
                            data = sock.recv(4096)
                            if not data:
                                return
                                
                            if sock is client_socket:
                                # Data from client to target
                                target_socket.send(data)
                            else:
                                # Data from target to client
                                client_socket.send(data)
                                
                        except socket.error as e:
                            if e.errno not in [socket.EAGAIN, socket.EWOULDBLOCK]:
                                return
                        except Exception as e:
                            self.logger.error(f"Data forwarding error: {e}")
                            return
                            
            except Exception as e:
                self.logger.error(f"Tunneling error: {e}")
                
        except Exception as e:
            self.logger.error(f"CONNECT method error: {e}")
        finally:
            try:
                client_socket.close()
            except:
                pass
            try:
                target_socket.close()
            except:
                pass
    
    def handle_request(self, client_socket, client_address):
        """Handle incoming HTTP request"""
        try:
            # Set socket timeout
            client_socket.settimeout(30)
            
            # Receive request with larger buffer
            request_data = b""
            try:
                while True:
                    chunk = client_socket.recv(4096)
                    if not chunk:
                        break
                    request_data += chunk
                    # Check if we have the complete headers
                    if b'\r\n\r\n' in request_data:
                        break
            except socket.timeout:
                self.logger.warning(f"Request timeout from {client_address[0]}")
                return
            except Exception as e:
                self.logger.error(f"Error receiving request: {e}")
                return
                
            if not request_data:
                return
                
            try:
                request_str = request_data.decode('utf-8', errors='ignore')
            except:
                self.logger.error("Failed to decode request")
                return
                
            # Parse request line
            lines = request_str.split('\n')
            if not lines:
                return
                
            request_line = lines[0].strip()
            parts = request_line.split(' ')
            if len(parts) < 3:
                return
                
            method, url, version = parts[0], parts[1], parts[2]
            
            # Parse URL
            if method == 'CONNECT':
                # Handle HTTPS tunneling
                try:
                    host_port = url.split(':')
                    target_host = host_port[0]
                    target_port = int(host_port[1]) if len(host_port) > 1 else 443
                except:
                    self.logger.error(f"Invalid CONNECT target: {url}")
                    return
                
                # Check if site is blocked
                if self.is_site_blocked(target_host):
                    self.log_request(client_address[0], method, f"https://{url}", blocked=True)
                    self.send_blocked_response(client_socket)
                    return
                
                self.log_request(client_address[0], method, f"https://{url}", blocked=False)
                self.handle_connect_method(client_socket, target_host, target_port)
                return
            else:
                # Handle HTTP requests
                if url.startswith('http://'):
                    parsed_url = urllib.parse.urlparse(url)
                    target_host = parsed_url.hostname
                    target_port = parsed_url.port or 80
                    full_url = url
                else:
                    # Relative URL, extract host from headers
                    host_header = None
                    for line in lines[1:]:
                        if line.lower().startswith('host:'):
                            host_header = line.split(':', 1)[1].strip()
                            break
                    
                    if not host_header:
                        self.logger.error("No Host header found")
                        return
                        
                    target_host = host_header.split(':')[0]
                    full_url = f"http://{host_header}{url}"
                
                # Check if site is blocked
                if self.is_site_blocked(target_host):
                    self.log_request(client_address[0], method, full_url, blocked=True)
                    self.send_blocked_response(client_socket)
                    return
                
                # Forward request with improved handling
                try:
                    # Prepare headers
                    headers = {}
                    body = ""
                    
                    # Find header section
                    header_end = request_str.find('\r\n\r\n')
                    if header_end == -1:
                        header_end = request_str.find('\n\n')
                        if header_end != -1:
                            body = request_str[header_end + 2:]
                    else:
                        body = request_str[header_end + 4:]
                    
                    # Parse headers
                    header_lines = request_str[:header_end].split('\n')[1:] if header_end != -1 else lines[1:]
                    for line in header_lines:
                        if ':' in line:
                            key, value = line.split(':', 1)
                            headers[key.strip()] = value.strip()
                    
                    # Remove proxy-specific headers
                    headers.pop('Proxy-Connection', None)
                    headers.pop('Proxy-Authorization', None)
                    
                    # Add standard headers if missing
                    if 'User-Agent' not in headers:
                        headers['User-Agent'] = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                    
                    # Ensure Connection header is properly set
                    headers['Connection'] = 'close'
                    
                    # Make request to target server with session for connection reuse
                    session = requests.Session()
                    session.headers.update(headers)
                    
                    # Configure session
                    session.verify = False  # Don't verify SSL certificates
                    try:
                        import urllib3
                        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
                    except ImportError:
                        pass
                    
                    if method == 'GET':
                        response = session.get(full_url, timeout=30, stream=True, allow_redirects=True)
                    elif method == 'POST':
                        response = session.post(full_url, data=body, timeout=30, stream=True, allow_redirects=True)
                    elif method == 'HEAD':
                        response = session.head(full_url, timeout=30, allow_redirects=True)
                    else:
                        response = session.request(method, full_url, data=body, timeout=30, stream=True, allow_redirects=True)
                    
                    # Log successful request
                    self.log_request(client_address[0], method, full_url, blocked=False, status_code=response.status_code)
                    
                    # Send response back to client
                    try:
                        response_line = f"HTTP/1.1 {response.status_code} {response.reason}\r\n"
                        client_socket.send(response_line.encode('utf-8'))
                        
                        # Send headers
                        for key, value in response.headers.items():
                            if key.lower() not in ['transfer-encoding', 'connection', 'content-encoding']:
                                header_line = f"{key}: {value}\r\n"
                                client_socket.send(header_line.encode('utf-8'))
                        
                        # Ensure connection close
                        client_socket.send(b'Connection: close\r\n')
                        client_socket.send(b'\r\n')
                        
                        # Send body
                        if method != 'HEAD':
                            try:
                                for chunk in response.iter_content(chunk_size=8192):
                                    if chunk:
                                        client_socket.send(chunk)
                            except Exception as e:
                                self.logger.error(f"Error sending response body: {e}")
                                
                    except Exception as e:
                        self.logger.error(f"Error sending response: {e}")
                        
                except requests.RequestException as e:
                    self.logger.error(f"Request error for {full_url}: {e}")
                    try:
                        error_response = "HTTP/1.1 502 Bad Gateway\r\nContent-Type: text/html\r\nConnection: close\r\n\r\n<html><body><h1>502 Bad Gateway</h1><p>The proxy server encountered an error.</p></body></html>"
                        client_socket.send(error_response.encode('utf-8'))
                    except:
                        pass
                except Exception as e:
                    self.logger.error(f"Unexpected error handling {full_url}: {e}")
                    try:
                        error_response = "HTTP/1.1 500 Internal Server Error\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"
                        client_socket.send(error_response.encode('utf-8'))
                    except:
                        pass
                    
        except Exception as e:
            self.logger.error(f"Request handling error: {e}")
        finally:
            try:
                client_socket.close()
            except:
                pass
    
    def start(self):
        """Start the proxy server"""
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        
        try:
            server_socket.bind((self.host, self.port))
            server_socket.listen(100)  # Increased backlog
            
            self.logger.info(f"HTTP Proxy started on {self.host}:{self.port}")
            self.logger.info(f"Blocked sites: {len(self.blocked_sites)}")
            self.logger.info(f"Logs will be written to: {self.log_file}")
            
            while True:
                try:
                    client_socket, client_address = server_socket.accept()
                    self.logger.debug(f"Connection from {client_address}")
                    
                    # Set socket options for better performance
                    client_socket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                    
                    # Handle each client in a separate thread
                    client_thread = threading.Thread(
                        target=self.handle_request,
                        args=(client_socket, client_address)
                    )
                    client_thread.daemon = True
                    client_thread.start()
                    
                except socket.error as e:
                    self.logger.error(f"Socket accept error: {e}")
                    continue
                except Exception as e:
                    self.logger.error(f"Unexpected error accepting connection: {e}")
                    continue
                
        except KeyboardInterrupt:
            self.logger.info("Proxy server shutting down...")
        except Exception as e:
            self.logger.error(f"Server error: {e}")
        finally:
            server_socket.close()

if __name__ == "__main__":
    # Create and start proxy
    proxy = HTTPProxy(host='0.0.0.0', port=8888)
    proxy.start()
