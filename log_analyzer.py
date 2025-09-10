import json
import argparse
from datetime import datetime, timedelta
from collections import defaultdict
import os

class ProxyLogAnalyzer:
    def __init__(self, log_file='proxy_log.json'):
        self.log_file = log_file
        
    def load_logs(self, hours=24):
        """Load logs from the specified time period"""
        logs = []
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        if not os.path.exists(self.log_file):
            print(f"Log file {self.log_file} not found")
            return logs
            
        try:
            with open(self.log_file, 'r', encoding='utf-8') as f:
                for line in f:
                    try:
                        log_entry = json.loads(line.strip())
                        timestamp = datetime.fromisoformat(log_entry['timestamp'])
                        if timestamp >= cutoff_time:
                            logs.append(log_entry)
                    except (json.JSONDecodeError, KeyError, ValueError):
                        continue
        except Exception as e:
            print(f"Error reading log file: {e}")
            
        return logs
    
    def analyze_by_device(self, logs):
        """Analyze requests by device"""
        device_stats = defaultdict(lambda: {
            'total_requests': 0,
            'blocked_requests': 0,
            'allowed_requests': 0,
            'urls': set(),
            'blocked_urls': set()
        })
        
        for log in logs:
            device_key = f"{log['client_ip']} ({log.get('client_mac', 'Unknown MAC')})"
            stats = device_stats[device_key]
            
            stats['total_requests'] += 1
            stats['urls'].add(log['url'])
            
            if log['blocked']:
                stats['blocked_requests'] += 1
                stats['blocked_urls'].add(log['url'])
            else:
                stats['allowed_requests'] += 1
                
        return device_stats
    
    def analyze_blocked_sites(self, logs):
        """Analyze which sites are being blocked most"""
        blocked_counts = defaultdict(int)
        
        for log in logs:
            if log['blocked']:
                # Extract domain from URL
                try:
                    from urllib.parse import urlparse
                    parsed = urlparse(log['url'])
                    domain = parsed.netloc or parsed.path.split('/')[0]
                    blocked_counts[domain] += 1
                except:
                    blocked_counts[log['url']] += 1
                    
        return sorted(blocked_counts.items(), key=lambda x: x[1], reverse=True)
    
    def generate_report(self, hours=24):
        """Generate a comprehensive report"""
        logs = self.load_logs(hours)
        
        if not logs:
            print("No logs found for the specified time period")
            return
            
        print(f"\n=== PROXY LOG ANALYSIS REPORT ===")
        print(f"Time Period: Last {hours} hours")
        print(f"Total Requests: {len(logs)}")
        print(f"Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 50)
        
        # Overall statistics
        total_blocked = sum(1 for log in logs if log['blocked'])
        total_allowed = len(logs) - total_blocked
        
        print(f"\nOVERALL STATISTICS:")
        print(f"  Total Requests: {len(logs)}")
        print(f"  Allowed: {total_allowed} ({total_allowed/len(logs)*100:.1f}%)")
        print(f"  Blocked: {total_blocked} ({total_blocked/len(logs)*100:.1f}%)")
        
        # Device analysis
        device_stats = self.analyze_by_device(logs)
        print(f"\nDEVICE ACTIVITY:")
        for device, stats in sorted(device_stats.items(), key=lambda x: x[1]['total_requests'], reverse=True)[:10]:
            print(f"  {device}:")
            print(f"    Total: {stats['total_requests']}")
            print(f"    Allowed: {stats['allowed_requests']}")
            print(f"    Blocked: {stats['blocked_requests']}")
            print(f"    Unique URLs: {len(stats['urls'])}")
            if stats['blocked_urls']:
                print(f"    Blocked URLs: {', '.join(list(stats['blocked_urls'])[:3])}{'...' if len(stats['blocked_urls']) > 3 else ''}")
            print()
        
        # Top blocked sites
        blocked_sites = self.analyze_blocked_sites(logs)
        if blocked_sites:
            print(f"TOP BLOCKED SITES:")
            for site, count in blocked_sites[:10]:
                print(f"  {site}: {count} attempts")
        
        # Recent activity
        print(f"\nRECENT ACTIVITY (Last 10 requests):")
        recent_logs = sorted(logs, key=lambda x: x['timestamp'], reverse=True)[:10]
        for log in recent_logs:
            timestamp = datetime.fromisoformat(log['timestamp']).strftime('%H:%M:%S')
            status = "BLOCKED" if log['blocked'] else "ALLOWED"
            print(f"  {timestamp} - {log['client_ip']} - {status} - {log['url']}")

def main():
    parser = argparse.ArgumentParser(description='Analyze HTTP Proxy Logs')
    parser.add_argument('--hours', type=int, default=24, help='Hours of logs to analyze (default: 24)')
    parser.add_argument('--log-file', default='proxy_log.json', help='Path to log file')
    
    args = parser.parse_args()
    
    analyzer = ProxyLogAnalyzer(args.log_file)
    analyzer.generate_report(args.hours)

if __name__ == "__main__":
    main()
