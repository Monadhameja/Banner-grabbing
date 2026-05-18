import nmap
import tkinter as tk
from tkinter import filedialog, messagebox
import threading

def scan_with_nmap(ip, ports, log_file_path, output_text, status_label):
    try:
        scanner = nmap.PortScanner()
        ports_str = ','.join(str(p.strip()) for p in ports.split(',') if p.strip().isdigit())

        output_text.insert(tk.END, f"\n[*] Scanning {ip} on ports: {ports_str}\n")
        output_text.see(tk.END)
        status_label.config(text="Scanning...")

        scanner.scan(hosts=ip, ports=ports_str, arguments='-sV -Pn')

        with open(log_file_path, "w") as log_file:
            log_file.write(f"Port Scan Results for {ip}\n")
            log_file.write("=" * 50 + "\n")

            if ip in scanner.all_hosts():
                log_file.write("\nPort Scan Results:\n")
                for port in scanner[ip]['tcp']:
                    try:
                        state = scanner[ip]['tcp'][port]['state']
                        service = scanner[ip]['tcp'][port]['name']
                        product = scanner[ip]['tcp'][port].get('product', '')
                        version = scanner[ip]['tcp'][port].get('version', '')
                        banner = f"{product} {version}".strip()

                        line = f"[+] {ip}:{port} is {state} - {service} - {banner}\n"
                        output_text.insert(tk.END, line)
                        log_file.write(line)
                    except KeyError:
                        line = f"[-] {ip}:{port} is not responding or closed.\n"
                        output_text.insert(tk.END, line)
                        log_file.write(line)
            else:
                msg = f"[-] Host {ip} is unreachable.\n"
                output_text.insert(tk.END, msg)
                log_file.write(msg)

            output_text.insert(tk.END, "[+] Port scanning complete.\n")
            log_file.write("\n[+] Port scanning complete.\n")
            status_label.config(text="Scan Complete")

    except Exception as e:
        output_text.insert(tk.END, f"[!] Error: {str(e)}\n")
        status_label.config(text="Error")

def start_scan(ip_entry, ports_entry, output_text, status_label):
    ip = ip_entry.get().strip()
    ports = ports_entry.get().strip()

    if not ip or not ports:
        messagebox.showerror("Input Error", "Please enter both IP and ports.")
        return

    log_file_path = filedialog.asksaveasfilename(
        defaultextension=".txt",
        filetypes=[("Text files", "*.txt")],
        initialfile=f"scan_results_{ip.replace('.', '_')}.txt",
        title="Save Scan Results As"
    )

    if not log_file_path:
        return

    output_text.delete(1.0, tk.END)
    status_label.config(text="Starting scan...")

    # Use threading to keep GUI responsive
    thread = threading.Thread(target=scan_with_nmap, args=(ip, ports, log_file_path, output_text, status_label))
    thread.start()

def create_gui():
    root = tk.Tk()
    root.title("Nmap Banner Grabbing Tool")
    root.geometry("700x500")
    root.configure(bg="#2c2f33")

    tk.Label(root, text="Enter Target IP or Hostname:", bg="#2c2f33", fg="white").pack(pady=5)
    ip_entry = tk.Entry(root, width=50)
    ip_entry.pack(pady=5)

    tk.Label(root, text="Enter Ports (comma-separated):", bg="#2c2f33", fg="white").pack(pady=5)
    ports_entry = tk.Entry(root, width=50)
    ports_entry.insert(0, "21,22,23,25,53,80,110,143,443,587,3306,8080")
    ports_entry.pack(pady=5)

    scan_button = tk.Button(root, text="Scan", command=lambda: start_scan(ip_entry, ports_entry, output_text, status_label))
    scan_button.pack(pady=10)

    output_text = tk.Text(root, height=18, width=85, bg="black", fg="lime", font=("Courier", 10))
    output_text.pack(pady=10)

    status_label = tk.Label(root, text="", bg="#2c2f33", fg="cyan")
    status_label.pack(pady=5)

    root.mainloop()

if __name__ == "__main__":
    create_gui()
