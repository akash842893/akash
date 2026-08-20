from datetime import datetime
from sqlalchemy.orm import Session
from database.models import CarbonOptimization, SystemEvent
from backend.config import logger

class CarbonOptimizerService:
    @staticmethod
    def get_carbon_summary(db: Session) -> dict:
        """
        Returns high-level carbon optimization metrics calculated dynamically from database state.
        
        Calculations:
        1. Carbon Score: Average of numerical percentages extracted from all CarbonOptimization.efficiency_class strings.
        2. Total CO2 Saved: Scaled based on standard baseline (1.0 tons) plus 0.12 tons per executed system migration events.
        3. CO2 Saved Trend Pct: Percentage change of average carbon impact versus a standard carbon baseline (350g/h).
        4. Grid Intensity: Dynamic average of intensity_g_kwh across all services.
        """
        records = db.query(CarbonOptimization).all()
        
        # 1. Calculate Carbon Score from average efficiency percentages
        total_eff = 0
        count_eff = 0
        for r in records:
            parts = r.efficiency_class.split("%")
            if parts and parts[0].strip().isdigit():
                total_eff += int(parts[0].strip())
                count_eff += 1
        carbon_score = round(total_eff / count_eff) if count_eff > 0 else 84
        
        if carbon_score >= 90:
            status = "Excellent"
        elif carbon_score >= 80:
            status = "Good"
        elif carbon_score >= 65:
            status = "Moderate"
        else:
            status = "Critical"
            
        # 2. Calculate Total CO2 Saved based on logged system migration events
        migration_count = db.query(SystemEvent).filter(SystemEvent.event_type == "Migration").count()
        total_co2_saved = round(1.0 + (migration_count * 0.12), 2)
        
        # 3. Calculate CO2 Saved Trend Pct based on average impact vs. baseline of 350g/h
        total_impact = sum(r.carbon_impact_g_h for r in records)
        avg_impact = total_impact / len(records) if records else 150.0
        # Positive values represent reduction from baseline (savings), negative represent exceedance
        co2_saved_trend_pct = round(((350.0 - avg_impact) / 350.0) * 100, 1)
        
        # 4. Calculate Grid Intensity as average of registered services
        avg_intensity = sum(r.intensity_g_kwh for r in records) / len(records) if records else 342.0
        
        return {
            "carbon_score": carbon_score,
            "carbon_score_status": status,
            "total_co2_saved_tons": total_co2_saved,
            "co2_saved_trend_pct": co2_saved_trend_pct,
            "grid_intensity_g_kwh": round(avg_intensity),
            "grid_intensity_region": "US-East-01"
        }

    @staticmethod
    def get_green_region_recommendations() -> list:
        """
        Returns green region recommendations for compute workloads.
        """
        return [
            {
                "region": "US-West (Oregon)",
                "grid_intensity": 180,
                "savings_pct": 47,
                "status": "Recommended",
                "reason": "Schedule non-critical batch migrations."
            },
            {
                "region": "EU-North (Sweden)",
                "grid_intensity": 24,
                "savings_pct": 92,
                "status": "Highly Optimal",
                "reason": "High efficiency hydro-geothermal powered."
            }
        ]

    @staticmethod
    def get_service_power_profile(db: Session) -> list:
        """
        Retrieves the power consumption profiles of registered cloud services.
        """
        records = db.query(CarbonOptimization).all()
        result = []
        for r in records:
            result.append({
                "service_name": r.service_name,
                "resource_id": r.resource_id,
                "wattage": f"{int(r.wattage)}W",
                "source": "Coal-Dominant Grid" if r.intensity_g_kwh > 300 else 
                          ("Wind-Solar Mixed" if r.intensity_g_kwh > 100 else 
                           ("Gas-Turbine Backup" if r.intensity_g_kwh > 80 else "Hydro-Electric")),
                "efficiency": r.efficiency_class,
                "impact": "High" if r.carbon_impact_g_h > 300 else 
                          ("Medium" if r.carbon_impact_g_h > 100 else "Low" if r.carbon_impact_g_h > 20 else "Optimal"),
                "impact_g_h": f"{int(r.carbon_impact_g_h)}g/h"
            })
        return result

    @staticmethod
    def execute_carbon_action(db: Session, action_name: str) -> dict:
        """
        Triggers a carbon-aware migration or cleanup event.
        Logs it to SystemEvents and returns success metadata.
        """
        logger.info(f"Triggering carbon-aware action: {action_name}")
        
        # Log event in DB
        db.add(SystemEvent(
            timestamp=datetime.utcnow(),
            event_type="Migration",
            description=f"Carbon-aware optimization command '{action_name}' executed. Queue migrated to low-carbon grid.",
            severity="Info"
        ))
        
        # Optimize some low-efficiency service stats as a result!
        # If action is purges storage, let's optimize 'reporting-db-mirror'
        if "Purge" in action_name:
            target = db.query(CarbonOptimization).filter(CarbonOptimization.service_name == "reporting-db-mirror").first()
            if target:
                target.efficiency_class = "90% (High)"
                target.carbon_impact_g_h = 60.0
                target.wattage = 80.0
        # If queue transition, optimize 'payment-processor-prod'
        elif "Queue" in action_name:
            target = db.query(CarbonOptimization).filter(CarbonOptimization.service_name == "payment-processor-prod").first()
            if target:
                target.efficiency_class = "94% (V.High)"
                target.carbon_impact_g_h = 16.0
                target.wattage = 120.0
                
        db.commit()
        
        return {
            "status": "Success",
            "action": action_name,
            "message": f"Successfully completed carbon-aware operation: {action_name}"
        }
