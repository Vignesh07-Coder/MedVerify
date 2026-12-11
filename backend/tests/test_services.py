from app.services.ocr_service import triage_service
from app.services.ai_integration import AIFlowIntegration


def test_symptom_extraction_does_not_return_fallback():
    assert AIFlowIntegration.extract_symptoms_from_text("I am feeling okay") == []


def test_trihage_uses_age_for_infant():
    result = triage_service.analyze_symptoms(["rash"], age=0)
    assert "Infant" in result["recommendation"]


def test_trihage_duration_is_considered():
    result = triage_service.analyze_symptoms(["headache"], duration="progressive for two weeks")
    assert "Persistent" in result["recommendation"]
