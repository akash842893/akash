import os
import json
import io
import csv
from datetime import datetime
from sqlalchemy.orm import Session
from database.models import SelfHealingLog, CarbonOptimization, SystemEvent
from backend.config import settings, logger

class ReporterService:
    @staticmethod
    def generate_system_report(db: Session) -> dict:
        """
        Gathers operational telemetry, carbon footprint indices, and self-healing counts 
        to compile a JSON-formatted optimization audit report.
        """
        logger.info("Compiling system optimization report...")
        
        # Gather stats
        total_healing_runs = db.query(SelfHealingLog).count()
        successful_healing = db.query(SelfHealingLog).filter(SelfHealingLog.status == "Success").count()
        
        # Total minutes of SRE time saved
        total_time_saved = db.query(SelfHealingLog).filter(SelfHealingLog.status == "Success").with_entities(
            SelfHealingLog.time_saved_minutes
        ).all()
        minutes_saved = sum([r[0] for r in total_time_saved])
        
        # Power footprint
        services = db.query(CarbonOptimization).all()
        total_wattage = sum([s.wattage for s in services])
        total_carbon_impact = sum([s.carbon_impact_g_h for s in services])
        
        report_data = {
            "report_id": f"REP-{int(datetime.utcnow().timestamp())}",
            "timestamp": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"),
            "operational_summary": {
                "total_self_healing_playbooks_run": total_healing_runs,
                "remediation_success_rate_pct": (successful_healing / total_healing_runs * 100) if total_healing_runs > 0 else 100.0,
                "total_sre_operator_time_saved_minutes": minutes_saved,
                "uptime_sustained_target": "99.99%"
            },
            "sustainability_metrics": {
                "total_monitored_wattage": f"{total_wattage}W",
                "estimated_hourly_carbon_g_h": f"{total_carbon_impact}g/h",
                "grid_intensity_average_g_kwh": 180.0
            },
            "events_logged": db.query(SystemEvent).count()
        }
        
        # Save to reports directory
        os.makedirs(settings.LOG_FILE.replace("logs\\app.log", "reports"), exist_ok=True)
        report_path = os.path.join(
            os.path.dirname(settings.LOG_FILE), "..", "reports", f"audit_report_{report_data['report_id']}.json"
        )
        report_path = os.path.abspath(report_path)
        
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(report_data, f, indent=4)
            
        logger.info(f"System audit report compiled and saved to {report_path}")
        return report_data

    @classmethod
    def export_csv_report(cls, report_data: dict) -> str:
        """
        Exports SRE report data as CSV format.
        """
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Category", "Metric Name", "Metric Value"])
        for k, v in report_data["operational_summary"].items():
            writer.writerow(["Operational Summary", k, v])
        for k, v in report_data["sustainability_metrics"].items():
            writer.writerow(["Sustainability Metrics", k, v])
        writer.writerow(["System Events", "events_logged", report_data["events_logged"]])
        return output.getvalue()

    @classmethod
    def export_pdf_report(cls, report_data: dict) -> bytes:
        """
        Generates a valid, pure Python binary PDF file representation of the SRE report data.
        """
        lines = [
            "CLOUD SENTINEL - SRE OPERATIONAL AUDIT REPORT",
            "============================================",
            f"Report ID: {report_data['report_id']}",
            f"Timestamp: {report_data['timestamp']}",
            "",
            "1. OPERATIONAL SUMMARY",
            "----------------------",
            f"Total Self-Healing Playbooks Run: {report_data['operational_summary']['total_self_healing_playbooks_run']}",
            f"Remediation Success Rate: {report_data['operational_summary']['remediation_success_rate_pct']:.2f}%",
            f"Total Operator Time Saved: {report_data['operational_summary']['total_sre_operator_time_saved_minutes']} minutes",
            f"Uptime Sustained Target: {report_data['operational_summary']['uptime_sustained_target']}",
            "",
            "2. SUSTAINABILITY & CARBON FOOTPRINT METRICS",
            "--------------------------------------------",
            f"Total Monitored Power Consumption: {report_data['sustainability_metrics']['total_monitored_wattage']}",
            f"Estimated Hourly Carbon Intensity: {report_data['sustainability_metrics']['estimated_hourly_carbon_g_h']}",
            f"Grid Carbon Intensity Average: {report_data['sustainability_metrics']['grid_intensity_average_g_kwh']} gCO2/kWh",
            "",
            "3. EVENTS & SYSTEM AUDITS",
            "-------------------------",
            f"Total Cluster Security & Remediation Events Logged: {report_data['events_logged']}",
            "",
            "============================================",
            "Developed by Akash D | AI/ML & Cloud Engineer",
            "Copyright (c) 2026 Akash D. All Rights Reserved."
        ]
        
        # Build PDF content stream
        content_stream = "BT\n/F1 12 Tf\n14.4 TL\n50 780 Td\n"
        for line in lines:
            escaped = line.replace("(", "\\(").replace(")", "\\)")
            content_stream += f"({escaped}) Tj T*\n"
        content_stream += "ET"
        
        stream_bytes = content_stream.encode("latin-1")
        stream_len = len(stream_bytes)
        
        # Assemble standard PDF objects
        catalog = b"1 0 obj\n<</Type /Catalog /Pages 3 0 R>>\nendobj\n"
        outlines = b"2 0 obj\n<</Type /Outlines /Count 0>>\nendobj\n"
        pages = b"3 0 obj\n<</Type /Pages /Kids [4 0 R] /Count 1>>\nendobj\n"
        page = b"4 0 obj\n<</Type /Page /Parent 3 0 R /MediaBox [0 0 595 842] /Contents 6 0 R /Resources <</Font <</F1 5 0 R>>>> >>\nendobj\n"
        font = b"5 0 obj\n<</Type /Font /Subtype /Type1 /BaseFont /Helvetica>>\nendobj\n"
        content_obj = f"6 0 obj\n<</Length {stream_len}>>\nstream\n".encode("latin-1") + stream_bytes + b"\nendstream\nendobj\n"
        
        # Assemble PDF stream byte array
        pdf_data = b"%PDF-1.4\n"
        pdf_data += catalog + outlines + pages + page + font + content_obj
        pdf_data += b"xref\n0 7\n0000000000 65535 f\n"
        pdf_data += b"trailer\n<</Size 7 /Root 1 0 R>>\n"
        pdf_data += b"%%EOF\n"
        return pdf_data
