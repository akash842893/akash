import os
import sys
import time
import socket
import platform
import json
import asyncio
from datetime import datetime
import psutil
from database.connection import SessionLocal
from database.models import SystemTelemetry
from backend.config import logger

# Store previous network bytes to calculate bandwidth upload/download speeds
_prev_net_sent = 0
_prev_net_recv = 0
_prev_time = 0.0

class SystemTelemetryService:
    @staticmethod
    def collect_system_telemetry() -> dict:
        """
        Gathers actual system performance metrics from the host laptop.
        Handles access denied errors gracefully for each metric.
        """
        global _prev_net_sent, _prev_net_recv, _prev_time
        
        now_time = time.time()
        
        # 1. OS & Uptime
        hostname = socket.gethostname()
        os_version = f"{platform.system()} {platform.release()} (Version {platform.version()})"
        boot_time = 0.0
        uptime = 0.0
        try:
            boot_time = psutil.boot_time()
            uptime = now_time - boot_time
        except Exception as e:
            logger.error(f"Telemetry Collector: Failed to read boot time/uptime: {str(e)}")

        # 2. CPU Details
        cpu_usage = 0.0
        cpu_cores = 1
        cpu_frequency = 0.0
        try:
            cpu_usage = psutil.cpu_percent(interval=0.1)
            cpu_cores = psutil.cpu_count()
            freq = psutil.cpu_freq()
            if freq:
                cpu_frequency = freq.current
        except Exception as e:
            logger.error(f"Telemetry Collector: Failed to read CPU metrics: {str(e)}")

        # 3. RAM Details
        ram_total = 0.0
        ram_used = 0.0
        ram_available = 0.0
        ram_percent = 0.0
        try:
            mem = psutil.virtual_memory()
            ram_total = mem.total
            ram_used = mem.used
            ram_available = mem.available
            ram_percent = mem.percent
        except Exception as e:
            logger.error(f"Telemetry Collector: Failed to read Memory metrics: {str(e)}")

        # 4. Disk Details
        disk_total = 0.0
        disk_used = 0.0
        disk_free = 0.0
        disk_percent = 0.0
        try:
            usage = psutil.disk_usage('/')
            disk_total = usage.total
            disk_used = usage.used
            disk_free = usage.free
            disk_percent = usage.percent
        except Exception as e:
            logger.error(f"Telemetry Collector: Failed to read Disk usage: {str(e)}")

        # 5. Disk IO Details
        disk_read_bytes = 0.0
        disk_write_bytes = 0.0
        try:
            io = psutil.disk_io_counters()
            if io:
                disk_read_bytes = io.read_bytes
                disk_write_bytes = io.write_bytes
        except Exception as e:
            logger.error(f"Telemetry Collector: Failed to read Disk IO: {str(e)}")

        # 6. Network Details & Speed calculation
        net_bytes_sent = 0.0
        net_bytes_recv = 0.0
        net_upload_speed = 0.0
        net_download_speed = 0.0
        try:
            net_io = psutil.net_io_counters()
            if net_io:
                net_bytes_sent = net_io.bytes_sent
                net_bytes_recv = net_io.bytes_recv
                
                if _prev_time > 0:
                    dt = now_time - _prev_time
                    if dt > 0:
                        # Compute upload/download speed in Mbps
                        net_upload_speed = ((net_bytes_sent - _prev_net_sent) * 8.0) / (dt * 1000000.0)
                        net_download_speed = ((net_bytes_recv - _prev_net_recv) * 8.0) / (dt * 1000000.0)
                        
                _prev_net_sent = net_bytes_sent
                _prev_net_recv = net_bytes_recv
                _prev_time = now_time
        except Exception as e:
            logger.error(f"Telemetry Collector: Failed to read Network metrics: {str(e)}")

        # 7. Processes Details
        running_processes_count = 0
        top_cpu_processes = []
        top_mem_processes = []
        try:
            processes = []
            for p in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
                try:
                    processes.append(p.info)
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    pass
            
            running_processes_count = len(processes)
            
            # Map top 10 CPU
            sorted_cpu = sorted(processes, key=lambda x: x.get('cpu_percent') or 0.0, reverse=True)[:10]
            top_cpu_processes = [{
                "pid": p["pid"],
                "name": p["name"],
                "cpu_percent": p["cpu_percent"] or 0.0,
                "memory_percent": round(p["memory_percent"] or 0.0, 2)
            } for p in sorted_cpu]
            
            # Map top 10 Mem
            sorted_mem = sorted(processes, key=lambda x: x.get('memory_percent') or 0.0, reverse=True)[:10]
            top_mem_processes = [{
                "pid": p["pid"],
                "name": p["name"],
                "cpu_percent": p["cpu_percent"] or 0.0,
                "memory_percent": round(p["memory_percent"] or 0.0, 2)
            } for p in sorted_mem]
        except Exception as e:
            logger.error(f"Telemetry Collector: Failed to gather system processes: {str(e)}")

        return {
            "hostname": hostname,
            "os_version": os_version,
            "boot_time": float(boot_time),
            "uptime": float(uptime),
            "cpu_usage": float(cpu_usage),
            "cpu_cores": int(cpu_cores),
            "cpu_frequency": float(cpu_frequency),
            "ram_total": float(ram_total),
            "ram_used": float(ram_used),
            "ram_available": float(ram_available),
            "ram_percent": float(ram_percent),
            "disk_total": float(disk_total),
            "disk_used": float(disk_used),
            "disk_free": float(disk_free),
            "disk_percent": float(disk_percent),
            "disk_read_bytes": float(disk_read_bytes),
            "disk_write_bytes": float(disk_write_bytes),
            "net_bytes_sent": float(net_bytes_sent),
            "net_bytes_recv": float(net_bytes_recv),
            "net_upload_speed": float(net_upload_speed),
            "net_download_speed": float(net_download_speed),
            "running_processes_count": int(running_processes_count),
            "top_cpu_processes": top_cpu_processes,
            "top_mem_processes": top_mem_processes
        }

async def local_system_telemetry_loop(state):
    """
    Background worker loop gathering laptop telemetry data every 5 seconds.
    Committer context handles DB session lifetimes cleanly.
    """
    logger.info("System Telemetry: Background Laptop Telemetry loop initialized (5s interval)")
    
    while state.get("running", True):
        try:
            # Collect data
            data = SystemTelemetryService.collect_system_telemetry()
            
            db = SessionLocal()
            record = SystemTelemetry(
                timestamp=datetime.utcnow(),
                hostname=data["hostname"],
                os_version=data["os_version"],
                boot_time=data["boot_time"],
                uptime=data["uptime"],
                cpu_usage=data["cpu_usage"],
                cpu_cores=data["cpu_cores"],
                cpu_frequency=data["cpu_frequency"],
                ram_total=data["ram_total"],
                ram_used=data["ram_used"],
                ram_available=data["ram_available"],
                ram_percent=data["ram_percent"],
                disk_total=data["disk_total"],
                disk_used=data["disk_used"],
                disk_free=data["disk_free"],
                disk_percent=data["disk_percent"],
                disk_read_bytes=data["disk_read_bytes"],
                disk_write_bytes=data["disk_write_bytes"],
                net_bytes_sent=data["net_bytes_sent"],
                net_bytes_recv=data["net_bytes_recv"],
                net_upload_speed=data["net_upload_speed"],
                net_download_speed=data["net_download_speed"],
                running_processes_count=data["running_processes_count"],
                top_cpu_processes=json.dumps(data["top_cpu_processes"]),
                top_mem_processes=json.dumps(data["top_mem_processes"])
            )
            db.add(record)
            db.commit()
            db.close()
        except Exception as e:
            logger.error(f"System Telemetry Loop execution exception: {str(e)}")
            
        await asyncio.sleep(5)
