# HTTP Proxy Server with Site Blocking and Request Logging

A comprehensive HTTP proxy server that can block specific websites and log all requests with device information including IP addresses and MAC addresses.

## Features

- **HTTP/HTTPS Proxy**: Handles both HTTP and HTTPS traffic through CONNECT tunneling
- **Site Blocking**: Block websites using exact matches or wildcard patterns
- **Request Logging**: Logs all requests to JSON format with timestamps
- **Device Tracking**: Captures client IP addresses and MAC addresses when possible
- **Real-time Monitoring**: GUI application for real-time monitoring and control
- **Log Analysis**: Built-in analytics for viewing statistics and trends
- **Easy Configuration**: Simple text file configuration for blocked sites

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Start the Proxy Server

**Command Line:**
```bash
python http_proxy.py
```

**GUI (Recommended):**
```bash
python proxy_gui.py
```

### 3. Configure Client Devices

Set your devices to use the proxy:
- **Proxy Host**: The IP address of the machine running the proxy
- **Proxy Port**: 8888 (default) or your configured port
- **Protocol**: HTTP Proxy

## Files Description

### Core Files

- **`http_proxy.py`** - Main proxy server implementation
- **`proxy_gui.py`** - GUI control panel for managing the proxy
- **`log_analyzer.py`** - Command-line tool for analyzing request logs
- **`blocked_sites.txt`** - Configuration file listing sites to block
- **`requirements.txt`** - Python dependencies

### Generated Files

- **`proxy_log.json`** - JSON log file containing all request details
- **`proxy_debug.log`** - Debug log file for troubleshooting

## Configuration

### Blocking Sites

Edit `blocked_sites.txt` to add or remove blocked websites:

```
# Social Media
facebook.com
www.facebook.com
*.instagram.com

# Gambling
*.gambling.com
*.casino.com

# Use wildcards for pattern matching
*.badcategory.com
```

**Supported Patterns:**
- Exact match: `facebook.com`
- Wildcard prefix: `*.gambling.com` (blocks any subdomain)
- Full wildcards: `*gambling*` (blocks any domain containing "gambling")

### Proxy Settings

The proxy runs on `0.0.0.0:8888` by default. You can modify this in:
- GUI: Server Control tab
- Command line: Edit the `http_proxy.py` file

## Usage

### Using the GUI

1. **Start the GUI**: `python proxy_gui.py`
2. **Server Control Tab**: Start/stop the proxy server
3. **Blocked Sites Tab**: Manage the list of blocked websites
4. **Request Logs Tab**: View all logged requests in real-time
5. **Statistics Tab**: View analytics and usage statistics

### Command Line Options

**Start Proxy:**
```bash
python http_proxy.py
```

**Analyze Logs:**
```bash
python log_analyzer.py --hours 24
python log_analyzer.py --hours 72 --log-file custom_log.json
```

## Log Format

Each request is logged as a JSON object:

```json
{
  "timestamp": "2025-09-10T15:30:45.123456",
  "client_ip": "192.168.1.100",
  "client_mac": "00:11:22:33:44:55",
  "hostname": "DESKTOP-ABC123",
  "method": "GET",
  "url": "https://www.example.com/page",
  "blocked": false,
  "status_code": 200
}
```

## Device Information

The proxy attempts to capture:
- **IP Address**: Always captured
- **MAC Address**: Captured for local network devices
- **Hostname**: Captured when DNS resolution is possible

## Security Considerations

- The proxy logs all web traffic - ensure compliance with privacy policies
- MAC address detection works best on local networks
- HTTPS traffic is tunneled (encrypted) but URLs are still logged
- Consider firewall rules to prevent proxy bypass

## Troubleshooting

### Common Issues

**"Permission denied" on port 8888:**
- Try a different port (e.g., 8080, 3128)
- Run as administrator on Windows
- Check if another service is using the port

**MAC addresses showing as "Unknown":**
- This is normal for remote clients
- MAC addresses are only available for local network devices
- The proxy will still log IP addresses and hostnames

**Sites not being blocked:**
- Check the `blocked_sites.txt` format
- Ensure the proxy is properly configured on client devices
- Verify the domain spelling and wildcard patterns

### Debug Logs

Check `proxy_debug.log` for detailed error information:
```bash
tail -f proxy_debug.log
```

## Advanced Usage

### Custom Blocked Sites Management

You can programmatically manage blocked sites:

```python
from http_proxy import HTTPProxy

proxy = HTTPProxy()
proxy.blocked_sites.add("newsite.com")
proxy.blocked_sites.remove("oldsite.com")
```

### Log Analysis

The log analyzer provides detailed insights:

```bash
# Analyze last 48 hours
python log_analyzer.py --hours 48

# Custom log file
python log_analyzer.py --log-file /path/to/custom_log.json
```

### Running as a Service

To run the proxy as a Windows service or Linux daemon, consider using:
- **Windows**: NSSM (Non-Sucking Service Manager)
- **Linux**: systemd service files

## Legal and Ethical Use

This proxy is intended for:
- Network administration
- Parental controls
- Educational environments
- Corporate content filtering

Ensure you:
- Have proper authorization to monitor network traffic
- Comply with local privacy laws
- Inform users about traffic monitoring
- Use responsibly and ethically

## License

This project is provided as-is for educational and legitimate network administration purposes.

## Support

For issues or questions:
1. Check the troubleshooting section
2. Review the debug logs
3. Ensure all dependencies are installed
4. Verify network configuration
