import numpy as np
import pandas as pd
from backend.config import logger
from machine_learning.trainer import FEATURE_NAMES, load_model_assets

try:
    import shap
    HAS_SHAP = True
except ImportError:
    HAS_SHAP = False
    logger.warning("SHAP package not imported. Falling back to feature importance attribution.")

# In-memory explanation cache
_explain_cache = {}
_EXPLAIN_CACHE_MAX_SIZE = 128

def _save_to_cache(cache_key, contributions):
    global _explain_cache
    if len(_explain_cache) >= _EXPLAIN_CACHE_MAX_SIZE:
        # Evict oldest entry (FIFO)
        oldest = next(iter(_explain_cache))
        _explain_cache.pop(oldest, None)
    _explain_cache[cache_key] = contributions

def explain_prediction(feature_dict: dict, model=None, scaler=None) -> dict:
    """
    Computes local feature contribution weights (SHAP values or fallback weights)
    for a given feature vector.
    
    Args:
        feature_dict (dict): Dictionary mapping feature names to their current values.
        model: Pre-loaded classifier model (optional).
        scaler: Pre-loaded feature scaler (optional).
        
    Returns:
        dict: A dictionary mapping each feature name to its contribution weight (percentage-like).
    """
    if model is None or scaler is None:
        model, scaler = load_model_assets()
        
    # Generate hashable cache key (round values to 2 decimals for stability)
    cache_key = tuple(sorted((k, round(float(v), 2)) for k, v in feature_dict.items()))
    if cache_key in _explain_cache:
        return _explain_cache[cache_key]
    
    # Order features correctly as a DataFrame to keep feature names
    features_df = pd.DataFrame([feature_dict])[FEATURE_NAMES]
    
    # Scale features
    features_scaled = scaler.transform(features_df)
    
    # Predict probability
    probability = model.predict_proba(features_scaled)[0][1] # Probability of anomaly (1)
    
    contributions = {}
    
    if HAS_SHAP:
        try:
            # We initialize TreeExplainer on the random forest model
            explainer = shap.TreeExplainer(model)
            shap_values = explainer.shap_values(features_scaled)
            
            # For random forest in sklearn: shap_values is a list of arrays [class_0_shap, class_1_shap]
            # or a single 3D array depending on shap version. Let's handle it safely.
            if isinstance(shap_values, list):
                # Class 1 (anomaly) SHAP values
                local_shap = shap_values[1][0]
            elif len(shap_values.shape) == 3:
                # Shape is (samples, features, classes)
                local_shap = shap_values[0, :, 1]
            else:
                # Fallback to absolute index
                local_shap = shap_values[0] if len(shap_values.shape) == 2 else shap_values
                
            # If the shap output is 1-dimensional but not matching feature length, safe fallback
            if len(local_shap) != len(FEATURE_NAMES):
                raise ValueError("SHAP dimension mismatch")
                
            # Normalize to sum to 100% weight representation
            abs_shap = np.abs(local_shap)
            total_abs = np.sum(abs_shap)
            if total_abs > 0:
                normalized_weights = (abs_shap / total_abs) * 100
            else:
                normalized_weights = [100.0 / len(FEATURE_NAMES)] * len(FEATURE_NAMES)
                
            for i, name in enumerate(FEATURE_NAMES):
                # Store the actual raw SHAP sign (+/-) and the normalized absolute magnitude percentage
                # matching the visual dashboard requirement.
                contributions[name] = {
                    "shap_value": float(local_shap[i]),
                    "weight_pct": float(normalized_weights[i]),
                    "direction": "positive" if local_shap[i] >= 0 else "negative"
                }
            logger.info("SHAP explainability computed successfully.")
            _save_to_cache(cache_key, contributions)
            return contributions
        except Exception as e:
            logger.warning(f"Error computing SHAP values: {str(e)}. Falling back to deviation-weighted model attribution.")

    # --- FALLBACK EXPLANATION ENGINE ---
    # We calculate the deviation from standard baseline (mean=0 in scaled space)
    # and multiply by model feature importance.
    importances = model.feature_importances_
    deviations = np.abs(features_scaled[0])
    
    # Compute proxy impact
    raw_impact = deviations * importances
    total_impact = np.sum(raw_impact)
    
    if total_impact > 0:
        normalized_weights = (raw_impact / total_impact) * 100
    else:
        normalized_weights = [100.0 / len(FEATURE_NAMES)] * len(FEATURE_NAMES)
        
    for i, name in enumerate(FEATURE_NAMES):
        # Direction is positive if value is higher than standard scale baseline
        direction = "positive" if features_scaled[0][i] >= 0 else "negative"
        contributions[name] = {
            "shap_value": float(features_scaled[0][i] * importances[i]),
            "weight_pct": float(normalized_weights[i]),
            "direction": direction
        }
    logger.info("Fallback deviation-based explainability computed successfully.")
    _save_to_cache(cache_key, contributions)
    return contributions

if __name__ == "__main__":
    # Test sample
    test_sample = {
        "heap_memory_growth_rate": 88.4,
        "gc_frequency_deviation": 12.4,
        "active_thread_count_overflow": 8402,
        "memory_swap_usage": 2.4,
        "cpu_usage": 82.0,
        "disk_write_latency": 5.8
    }
    explanation = explain_prediction(test_sample)
    print("Explanation:", explanation)
