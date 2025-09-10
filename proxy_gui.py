import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import json
import threading
import queue
import subprocess
import sys
import os
from datetime import datetime

class ProxyGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("HTTP Proxy Server - Control Panel")
        self.root.geometry("800x600")
        
        self.proxy_process = None
        self.log_queue = queue.Queue()
        self.is_monitoring = False
        
        self.setup_gui()
        
    def setup_gui(self):
        """Setup the GUI components"""
        # Create main notebook for tabs
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Server Control Tab
        self.setup_server_tab(notebook)
        
        # Blocked Sites Tab
        self.setup_blocked_sites_tab(notebook)
        
        # Logs Tab
        self.setup_logs_tab(notebook)
        
        # Statistics Tab
        self.setup_stats_tab(notebook)
        
    def setup_server_tab(self, notebook):
        """Setup server control tab"""
        server_frame = ttk.Frame(notebook)
        notebook.add(server_frame, text="Server Control")
        
        # Server status
        status_frame = ttk.LabelFrame(server_frame, text="Server Status")
        status_frame.pack(fill='x', padx=10, pady=5)
        
        self.status_label = ttk.Label(status_frame, text="Server Status: Stopped", font=('Arial', 12, 'bold'))
        self.status_label.pack(pady=10)
        
        # Server controls
        controls_frame = ttk.LabelFrame(server_frame, text="Controls")
        controls_frame.pack(fill='x', padx=10, pady=5)
        
        button_frame = ttk.Frame(controls_frame)
        button_frame.pack(pady=10)
        
        self.start_button = ttk.Button(button_frame, text="Start Proxy", command=self.start_proxy)
        self.start_button.pack(side='left', padx=5)
        
        self.stop_button = ttk.Button(button_frame, text="Stop Proxy", command=self.stop_proxy, state='disabled')
        self.stop_button.pack(side='left', padx=5)
        
        # Configuration
        config_frame = ttk.LabelFrame(server_frame, text="Configuration")
        config_frame.pack(fill='x', padx=10, pady=5)
        
        ttk.Label(config_frame, text="Host:").grid(row=0, column=0, sticky='w', padx=5, pady=2)
        self.host_entry = ttk.Entry(config_frame, width=15)
        self.host_entry.insert(0, "0.0.0.0")
        self.host_entry.grid(row=0, column=1, padx=5, pady=2)
        
        ttk.Label(config_frame, text="Port:").grid(row=0, column=2, sticky='w', padx=5, pady=2)
        self.port_entry = ttk.Entry(config_frame, width=10)
        self.port_entry.insert(0, "8888")
        self.port_entry.grid(row=0, column=3, padx=5, pady=2)
        
        # Live log display
        log_frame = ttk.LabelFrame(server_frame, text="Live Logs")
        log_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=15)
        self.log_text.pack(fill='both', expand=True, padx=5, pady=5)
        
    def setup_blocked_sites_tab(self, notebook):
        """Setup blocked sites management tab"""
        blocked_frame = ttk.Frame(notebook)
        notebook.add(blocked_frame, text="Blocked Sites")
        
        # Controls
        controls_frame = ttk.Frame(blocked_frame)
        controls_frame.pack(fill='x', padx=10, pady=5)
        
        ttk.Button(controls_frame, text="Load from File", command=self.load_blocked_sites).pack(side='left', padx=5)
        ttk.Button(controls_frame, text="Save to File", command=self.save_blocked_sites).pack(side='left', padx=5)
        ttk.Button(controls_frame, text="Add Site", command=self.add_blocked_site).pack(side='left', padx=5)
        ttk.Button(controls_frame, text="Remove Selected", command=self.remove_blocked_site).pack(side='left', padx=5)
        
        # Add site frame
        add_frame = ttk.Frame(blocked_frame)
        add_frame.pack(fill='x', padx=10, pady=5)
        
        ttk.Label(add_frame, text="Add Site:").pack(side='left')
        self.new_site_entry = ttk.Entry(add_frame, width=30)
        self.new_site_entry.pack(side='left', padx=5)
        self.new_site_entry.bind('<Return>', lambda e: self.add_blocked_site())
        
        # List of blocked sites
        list_frame = ttk.LabelFrame(blocked_frame, text="Blocked Sites List")
        list_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        # Create treeview for blocked sites
        self.blocked_tree = ttk.Treeview(list_frame, columns=('Site',), show='headings')
        self.blocked_tree.heading('Site', text='Blocked Site')
        self.blocked_tree.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Scrollbar for treeview
        scrollbar = ttk.Scrollbar(list_frame, orient='vertical', command=self.blocked_tree.yview)
        scrollbar.pack(side='right', fill='y')
        self.blocked_tree.configure(yscrollcommand=scrollbar.set)
        
        # Load initial blocked sites
        self.load_blocked_sites()
        
    def setup_logs_tab(self, notebook):
        """Setup logs viewing tab"""
        logs_frame = ttk.Frame(notebook)
        notebook.add(logs_frame, text="Request Logs")
        
        # Controls
        controls_frame = ttk.Frame(logs_frame)
        controls_frame.pack(fill='x', padx=10, pady=5)
        
        ttk.Button(controls_frame, text="Refresh Logs", command=self.refresh_logs).pack(side='left', padx=5)
        ttk.Button(controls_frame, text="Clear Logs", command=self.clear_logs).pack(side='left', padx=5)
        ttk.Button(controls_frame, text="Export Logs", command=self.export_logs).pack(side='left', padx=5)
        
        # Filter frame
        filter_frame = ttk.Frame(logs_frame)
        filter_frame.pack(fill='x', padx=10, pady=5)
        
        ttk.Label(filter_frame, text="Filter:").pack(side='left')
        self.filter_var = tk.StringVar()
        filter_combo = ttk.Combobox(filter_frame, textvariable=self.filter_var, values=['All', 'Blocked Only', 'Allowed Only'])
        filter_combo.set('All')
        filter_combo.pack(side='left', padx=5)
        filter_combo.bind('<<ComboboxSelected>>', lambda e: self.refresh_logs())
        
        # Logs treeview
        logs_list_frame = ttk.LabelFrame(logs_frame, text="Request Log Entries")
        logs_list_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        columns = ('Timestamp', 'IP', 'MAC', 'Method', 'URL', 'Status')
        self.logs_tree = ttk.Treeview(logs_list_frame, columns=columns, show='headings', height=15)
        
        for col in columns:
            self.logs_tree.heading(col, text=col)
            self.logs_tree.column(col, width=120)
        
        self.logs_tree.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Scrollbar for logs
        logs_scrollbar = ttk.Scrollbar(logs_list_frame, orient='vertical', command=self.logs_tree.yview)
        logs_scrollbar.pack(side='right', fill='y')
        self.logs_tree.configure(yscrollcommand=logs_scrollbar.set)
        
    def setup_stats_tab(self, notebook):
        """Setup statistics tab"""
        stats_frame = ttk.Frame(notebook)
        notebook.add(stats_frame, text="Statistics")
        
        # Controls
        controls_frame = ttk.Frame(stats_frame)
        controls_frame.pack(fill='x', padx=10, pady=5)
        
        ttk.Button(controls_frame, text="Refresh Stats", command=self.refresh_stats).pack(side='left', padx=5)
        
        # Statistics display
        self.stats_text = scrolledtext.ScrolledText(stats_frame, height=25)
        self.stats_text.pack(fill='both', expand=True, padx=10, pady=5)
        
    def start_proxy(self):
        """Start the proxy server"""
        try:
            host = self.host_entry.get().strip()
            port = self.port_entry.get().strip()
            
            if not host or not port:
                messagebox.showerror("Error", "Please enter valid host and port")
                return
                
            # Start proxy in a separate process
            cmd = [sys.executable, "http_proxy.py"]
            self.proxy_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                cwd=os.path.dirname(os.path.abspath(__file__))
            )
            
            self.status_label.config(text=f"Server Status: Running on {host}:{port}")
            self.start_button.config(state='disabled')
            self.stop_button.config(state='normal')
            
            # Start monitoring logs
            self.start_log_monitoring()
            
            messagebox.showinfo("Success", f"Proxy server started on {host}:{port}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to start proxy: {str(e)}")
            
    def stop_proxy(self):
        """Stop the proxy server"""
        try:
            if self.proxy_process:
                self.proxy_process.terminate()
                self.proxy_process = None
                
            self.status_label.config(text="Server Status: Stopped")
            self.start_button.config(state='normal')
            self.stop_button.config(state='disabled')
            
            self.is_monitoring = False
            
            messagebox.showinfo("Success", "Proxy server stopped")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to stop proxy: {str(e)}")
            
    def start_log_monitoring(self):
        """Start monitoring log file for new entries"""
        self.is_monitoring = True
        
        def monitor_logs():
            log_file = "proxy_log.json"
            if os.path.exists(log_file):
                with open(log_file, 'r') as f:
                    f.seek(0, 2)  # Go to end of file
                    
                    while self.is_monitoring:
                        line = f.readline()
                        if line:
                            try:
                                log_entry = json.loads(line.strip())
                                self.log_queue.put(log_entry)
                            except:
                                pass
                        else:
                            threading.Event().wait(0.1)  # Small delay
                            
        threading.Thread(target=monitor_logs, daemon=True).start()
        self.process_log_queue()
        
    def process_log_queue(self):
        """Process new log entries from queue"""
        try:
            while True:
                log_entry = self.log_queue.get_nowait()
                timestamp = datetime.fromisoformat(log_entry['timestamp']).strftime('%H:%M:%S')
                status = "BLOCKED" if log_entry['blocked'] else "ALLOWED"
                
                log_line = f"[{timestamp}] {status} - {log_entry['client_ip']} -> {log_entry['url']}\n"
                
                self.log_text.insert(tk.END, log_line)
                self.log_text.see(tk.END)
                
                # Keep only last 1000 lines
                if int(self.log_text.index('end-1c').split('.')[0]) > 1000:
                    self.log_text.delete('1.0', '100.0')
                    
        except queue.Empty:
            pass
            
        if self.is_monitoring:
            self.root.after(100, self.process_log_queue)
            
    def load_blocked_sites(self):
        """Load blocked sites from file"""
        try:
            # Clear current items
            for item in self.blocked_tree.get_children():
                self.blocked_tree.delete(item)
                
            # Load from file
            blocked_file = "blocked_sites.txt"
            if os.path.exists(blocked_file):
                with open(blocked_file, 'r') as f:
                    for line in f:
                        site = line.strip()
                        if site and not site.startswith('#'):
                            self.blocked_tree.insert('', 'end', values=(site,))
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load blocked sites: {str(e)}")
            
    def save_blocked_sites(self):
        """Save blocked sites to file"""
        try:
            blocked_file = "blocked_sites.txt"
            with open(blocked_file, 'w') as f:
                f.write("# Blocked sites list\n")
                f.write("# Add sites to block, one per line\n")
                f.write("# Use * for wildcards (e.g., *.gambling.com)\n\n")
                
                for item in self.blocked_tree.get_children():
                    site = self.blocked_tree.item(item)['values'][0]
                    f.write(f"{site}\n")
                    
            messagebox.showinfo("Success", "Blocked sites saved successfully")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save blocked sites: {str(e)}")
            
    def add_blocked_site(self):
        """Add a new blocked site"""
        site = self.new_site_entry.get().strip()
        if site:
            self.blocked_tree.insert('', 'end', values=(site,))
            self.new_site_entry.delete(0, tk.END)
            
    def remove_blocked_site(self):
        """Remove selected blocked site"""
        selected = self.blocked_tree.selection()
        if selected:
            for item in selected:
                self.blocked_tree.delete(item)
                
    def refresh_logs(self):
        """Refresh the logs display"""
        try:
            # Clear current items
            for item in self.logs_tree.get_children():
                self.logs_tree.delete(item)
                
            # Load logs
            log_file = "proxy_log.json"
            if os.path.exists(log_file):
                filter_type = self.filter_var.get()
                
                with open(log_file, 'r') as f:
                    logs = []
                    for line in f:
                        try:
                            log_entry = json.loads(line.strip())
                            logs.append(log_entry)
                        except:
                            continue
                            
                    # Apply filter and sort by timestamp
                    logs.sort(key=lambda x: x['timestamp'], reverse=True)
                    
                    for log_entry in logs[-1000:]:  # Show last 1000 entries
                        if filter_type == 'Blocked Only' and not log_entry['blocked']:
                            continue
                        elif filter_type == 'Allowed Only' and log_entry['blocked']:
                            continue
                            
                        timestamp = datetime.fromisoformat(log_entry['timestamp']).strftime('%Y-%m-%d %H:%M:%S')
                        status = "BLOCKED" if log_entry['blocked'] else "ALLOWED"
                        
                        self.logs_tree.insert('', 'end', values=(
                            timestamp,
                            log_entry['client_ip'],
                            log_entry.get('client_mac', 'Unknown'),
                            log_entry['method'],
                            log_entry['url'][:100] + '...' if len(log_entry['url']) > 100 else log_entry['url'],
                            status
                        ))
                        
        except Exception as e:
            messagebox.showerror("Error", f"Failed to refresh logs: {str(e)}")
            
    def clear_logs(self):
        """Clear all logs"""
        if messagebox.askyesno("Confirm", "Are you sure you want to clear all logs?"):
            try:
                log_file = "proxy_log.json"
                if os.path.exists(log_file):
                    open(log_file, 'w').close()
                self.refresh_logs()
                messagebox.showinfo("Success", "Logs cleared successfully")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to clear logs: {str(e)}")
                
    def export_logs(self):
        """Export logs to a file"""
        try:
            filename = filedialog.asksavefilename(
                defaultextension=".json",
                filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
            )
            
            if filename:
                log_file = "proxy_log.json"
                if os.path.exists(log_file):
                    import shutil
                    shutil.copy2(log_file, filename)
                    messagebox.showinfo("Success", f"Logs exported to {filename}")
                    
        except Exception as e:
            messagebox.showerror("Error", f"Failed to export logs: {str(e)}")
            
    def refresh_stats(self):
        """Refresh statistics display"""
        try:
            # Run log analyzer and capture output
            result = subprocess.run(
                [sys.executable, "log_analyzer.py"],
                capture_output=True,
                text=True,
                cwd=os.path.dirname(os.path.abspath(__file__))
            )
            
            self.stats_text.delete('1.0', tk.END)
            if result.stdout:
                self.stats_text.insert('1.0', result.stdout)
            else:
                self.stats_text.insert('1.0', "No statistics available. Make sure the proxy has been running and generating logs.")
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate statistics: {str(e)}")

def main():
    root = tk.Tk()
    app = ProxyGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()
