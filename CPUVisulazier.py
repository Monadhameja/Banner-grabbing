import tkinter as tk
from tkinter import ttk, messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

class Process:
    def __init__(self, pid, arrival, burst, priority=0):
        self.pid = pid
        self.arrival = int(arrival)
        self.burst = int(burst)
        self.priority = int(priority)
        self.remaining = int(burst)
        self.completed = False
        self.start_time = -1
        self.completion_time = -1
        self.waiting_time = 0
        self.turnaround_time = 0

def fcfs(processes):
    processes.sort(key=lambda p: p.arrival)
    time = 0
    gantt = []
    for p in processes:
        if time < p.arrival:
            time = p.arrival
        p.start_time = time
        time += p.burst
        p.completion_time = time
        p.turnaround_time = p.completion_time - p.arrival
        p.waiting_time = p.turnaround_time - p.burst
        gantt.append((p.pid, p.start_time, p.completion_time))
    return gantt

def sjf(processes):
    processes.sort(key=lambda p: (p.arrival, p.burst))
    time = 0
    gantt = []
    completed = 0
    n = len(processes)
    while completed < n:
        ready = [p for p in processes if p.arrival <= time and not p.completed]
        if not ready:
            time += 1
            continue
        p = min(ready, key=lambda x: x.burst)
        p.start_time = time
        time += p.burst
        p.completion_time = time
        p.turnaround_time = p.completion_time - p.arrival
        p.waiting_time = p.turnaround_time - p.burst
        p.completed = True
        gantt.append((p.pid, p.start_time, p.completion_time))
        completed += 1
    return gantt

def priority_scheduling(processes):
    processes.sort(key=lambda p: (p.arrival, p.priority))
    time = 0
    gantt = []
    completed = 0
    n = len(processes)
    while completed < n:
        ready = [p for p in processes if p.arrival <= time and not p.completed]
        if not ready:
            time += 1
            continue
        p = min(ready, key=lambda x: x.priority)
        p.start_time = time
        time += p.burst
        p.completion_time = time
        p.turnaround_time = p.completion_time - p.arrival
        p.waiting_time = p.turnaround_time - p.burst
        p.completed = True
        gantt.append((p.pid, p.start_time, p.completion_time))
        completed += 1
    return gantt

def round_robin(processes, quantum):
    time = 0
    queue = [p for p in sorted(processes, key=lambda p: p.arrival)]
    gantt = []
    ready_queue = []
    i = 0
    while queue or ready_queue:
        while i < len(queue) and queue[i].arrival <= time:
            ready_queue.append(queue[i])
            i += 1
        if not ready_queue:
            time += 1
            continue
        p = ready_queue.pop(0)
        if p.remaining == p.burst:
            p.start_time = time
        exec_time = min(p.remaining, quantum)
        gantt.append((p.pid, time, time + exec_time))
        time += exec_time
        p.remaining -= exec_time
        while i < len(queue) and queue[i].arrival <= time:
            ready_queue.append(queue[i])
            i += 1
        if p.remaining > 0:
            ready_queue.append(p)
        else:
            p.completion_time = time
            p.turnaround_time = p.completion_time - p.arrival
            p.waiting_time = p.turnaround_time - p.burst
    return gantt

def display_gantt(gantt, frame):
    fig, ax = plt.subplots(figsize=(6, 2))
    for pid, start, end in gantt:
        ax.barh(0, end - start, left=start, height=0.3, align='center', label=pid)
        ax.text((start + end) / 2, 0, pid, ha='center', va='center', color='white')
    ax.set_yticks([])
    ax.set_xlabel("Time")
    ax.set_title("Gantt Chart")
    ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.15), ncol=len(gantt))
    canvas = FigureCanvasTkAgg(fig, master=frame)
    canvas.draw()
    canvas.get_tk_widget().pack()

def simulate():
    try:
        n = int(entry_n.get())
        processes = []
        for i in range(n):
            pid = entries[i][0].get()
            arrival = int(entries[i][1].get())
            burst = int(entries[i][2].get())
            priority = int(entries[i][3].get()) if algo.get() == "Priority" else 0
            processes.append(Process(pid, arrival, burst, priority))
        quantum = int(entry_quantum.get()) if algo.get() == "Round Robin" else None
        for widget in output_frame.winfo_children():
            widget.destroy()
        if algo.get() == "FCFS":
            gantt = fcfs(processes)
        elif algo.get() == "SJF":
            gantt = sjf(processes)
        elif algo.get() == "Priority":
            gantt = priority_scheduling(processes)
        elif algo.get() == "Round Robin":
            gantt = round_robin(processes, quantum)
        display_gantt(gantt, output_frame)
        tk.Label(output_frame, text="\nResults:").pack()
        for p in processes:
            tk.Label(output_frame, text=f"{p.pid} - Waiting: {p.waiting_time}, Turnaround: {p.turnaround_time}").pack()
        avg_wait = sum(p.waiting_time for p in processes) / n
        avg_turn = sum(p.turnaround_time for p in processes) / n
        tk.Label(output_frame, text=f"\nAverage Waiting Time: {avg_wait:.2f}").pack()
        tk.Label(output_frame, text=f"Average Turnaround Time: {avg_turn:.2f}").pack()
    except Exception as e:
        messagebox.showerror("Error", str(e))

def create_input_fields():
    for widget in input_frame.winfo_children():
        widget.destroy()
    global entries
    entries = []
    for i in range(int(entry_n.get())):
        row = []
        for text in ["PID", "Arrival", "Burst", "Priority"]:
            e = tk.Entry(input_frame, width=10)
            e.insert(0, "0")
            e.pack(side=tk.LEFT)
            row.append(e)
        entries.append(row)

def update_quantum_visibility(*args):
    if algo.get() == "Round Robin":
        entry_quantum.pack()
    else:
        entry_quantum.pack_forget()

root = tk.Tk()
root.title("CPU Scheduling Visualizer")

frame = tk.Frame(root)
frame.pack()

tk.Label(frame, text="Number of Processes:").pack()
entry_n = tk.Entry(frame)
entry_n.pack()
tk.Button(frame, text="Set", command=create_input_fields).pack()

input_frame = tk.Frame(root)
input_frame.pack()

algo = ttk.Combobox(root, values=["FCFS", "SJF", "Priority", "Round Robin"])
algo.set("FCFS")
algo.pack()
algo.bind("<<ComboboxSelected>>", update_quantum_visibility)

entry_quantum = tk.Entry(root)
entry_quantum.insert(0, "2")  # Default quantum
entry_quantum.pack_forget()

output_frame = tk.Frame(root)
output_frame.pack()

tk.Button(root, text="Simulate", command=simulate).pack()

root.mainloop()
