"""Module A: Satellite Classification & Current Intensity Estimation Package.

Team: Ishhan, Ishika, Kirti.
"""

from vayumarg.module_a.contracts import (
    CurrentStateLabelsContract,
    InputQualityAssessment,
    ModuleAInferenceRequest,
    ModuleAInferenceResponse,
    ModuleAInferenceStatus,
    ModuleAIntensityEstimationOutput,
    SatelliteCropSummaryContract,
    SatelliteFeatureContract,
)
from vayumarg.module_a.service import (
    ModuleAInferenceService,
    get_module_a_service,
    predict_current_intensity,
)

__all__ = [
    "ModuleAInferenceRequest",
    "ModuleAInferenceResponse",
    "ModuleAInferenceStatus",
    "InputQualityAssessment",
    "ModuleAIntensityEstimationOutput",
    "SatelliteFeatureContract",
    "SatelliteCropSummaryContract",
    "CurrentStateLabelsContract",
    "ModuleAInferenceService",
    "get_module_a_service",
    "predict_current_intensity",
]
