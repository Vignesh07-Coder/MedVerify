"""
AI/OCR Service for MedVerify
Extracts text from medical images and analyzes symptoms
"""

import os
import re
import base64
from pathlib import Path
from typing import List, Dict, Any, Optional
from io import BytesIO

from app.core.config import settings

# Try to import EasyOCR (fallback if not installed)
try:
    import easyocr
    import numpy as np
    import cv2
    EASYOCR_AVAILABLE = True
except ImportError:
    EASYOCR_AVAILABLE = False
    print("EasyOCR dependencies are not available. OCR extraction is disabled.")

class OCRService:
    """OCR Service for extracting text from medical documents"""
    
    def __init__(self):
        self.reader = None
        self.initialization_error = ""
        if EASYOCR_AVAILABLE:
            try:
                model_dir = Path(settings.easyocr_model_dir)
                user_network_dir = model_dir / "user_network"
                model_dir.mkdir(parents=True, exist_ok=True)
                user_network_dir.mkdir(parents=True, exist_ok=True)
                os.environ.setdefault("EASYOCR_MODULE_PATH", str(model_dir))
                print(f"Loading EasyOCR model from {model_dir}...")
                self.reader = easyocr.Reader(
                    ['en'],
                    gpu=False,
                    model_storage_directory=str(model_dir),
                    user_network_directory=str(user_network_dir),
                    verbose=False,
                )
                print("EasyOCR loaded successfully!")
            except Exception as exc:
                self.initialization_error = str(exc)
                self.reader = None
                print(f"EasyOCR failed to initialize: {exc}")
    
    def extract_text_from_image(self, image_bytes: bytes) -> Dict[str, Any]:
        """
        Extract text from medical image/prescription
        
        Returns:
            {
                "extracted_text": str,
                "word_count": int,
                "confidence": float,
                "contains_emergency_keywords": bool
            }
        """
        if not image_bytes:
            return {
                "extracted_text": "",
                "word_count": 0,
                "confidence": 0,
                "contains_emergency_keywords": False,
                "error": "No image data"
            }
        
        # Use EasyOCR if available
        if self.reader:
            try:
                nparr = np.frombuffer(image_bytes, np.uint8)
                img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                
                if img is None:
                    return self._error_result("Could not decode image")
                
                results = self.reader.readtext(img)
                texts = [text for bbox, text, conf in results]
                full_text = " ".join(texts)
                avg_conf = sum(conf for bbox, text, conf in results) / len(results) if results else 0
                
                return self._format_result(full_text, len(texts), avg_conf)
                
            except Exception as e:
                return self._error_result(f"OCR error: {str(e)}")
        
        return self._error_result(
            self.initialization_error
            or "EasyOCR is not installed or failed to load. Install backend OCR dependencies before processing images."
        )
    
    def _error_result(self, error_msg: str) -> Dict[str, Any]:
        """Return a clear OCR failure instead of medical-looking fake text."""
        return {
            "extracted_text": "",
            "word_count": 0,
            "confidence": 0,
            "contains_emergency_keywords": False,
            "error": error_msg,
        }
    
    def _format_result(self, text: str, word_count: int, confidence: float, error: str = "") -> Dict[str, Any]:
        emergency_keywords = [
            "chest pain", "difficulty breathing", "severe bleeding",
            "heart attack", "stroke", "unconscious", "emergency",
            "critical", "immediate", "urgent"
        ]
        contains_emergency = any(kw in text.lower() for kw in emergency_keywords)
        
        result = {
            "extracted_text": text,
            "word_count": word_count,
            "confidence": round(confidence, 3),
            "contains_emergency_keywords": contains_emergency
        }
        if error:
            result["error"] = error
        return result

class TriageService:
    """Symptom triage service"""
    
    # Severity levels based on symptoms
    HIGH_SEVERITY_SYMPTOMS = [
        "chest pain", "difficulty breathing", "shortness of breath",
        "severe bleeding", "unconscious", "heart attack", "stroke",
        "severe allergic reaction", "cannot breathe", "trouble breathing"
    ]
    
    MEDIUM_SEVERITY_SYMPTOMS = [
        "fever", "vomiting", "diarrhea", "severe headache", 
        "injury", "cough", "nausea", "dehydration", "infection"
    ]
    
    @classmethod
    def analyze_symptoms(
        cls,
        symptoms: List[str],
        duration: Optional[str] = None,
        age: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Analyze symptoms and determine severity
        
        Returns:
            {
                "severity": "HIGH" | "MEDIUM" | "LOW",
                "reason": str,
                "recommendation": str,
                "symptoms_analyzed": List[str]
            }
        """
        import time
        
        symptoms_lower = [s.lower().strip() for s in symptoms if s.strip()]
        high_matches = []
        for symptom in symptoms_lower:
            high_matches.extend(
                match for match in cls.HIGH_SEVERITY_SYMPTOMS
                if match in symptom
            )
        
        if high_matches:
            high_matches = list(dict.fromkeys(high_matches))
            return {
                "severity": "HIGH",
                "reason": f"Detected: {', '.join(high_matches)}",
                "recommendation": "⚠️ Seek immediate medical attention. Call emergency services or go to nearest ER.",
                "symptoms_analyzed": symptoms,
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            }
        
        medium_symptoms = [
            match
            for symptom in symptoms_lower
            for match in cls.MEDIUM_SEVERITY_SYMPTOMS
            if match in symptom
        ]
        medium_symptoms = list(dict.fromkeys(medium_symptoms))
        if medium_symptoms:
            return {
                "severity": "MEDIUM",
                "reason": f"Reported: {', '.join(medium_symptoms)}",
                "recommendation": "🏥 Consult a physician within 24-48 hours. Monitor symptoms closely.",
                "symptoms_analyzed": symptoms,
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            }
        
        age_adjustment = ""
        if age is not None and age < 1:
            age_adjustment = " Infant presentation warrants prompt clinical review."
        elif age is not None and age >= 65:
            age_adjustment = " Older adult presentation warrants prompt clinical review."

        duration_adjustment = ""
        if duration and re.search(r"(week|month|persistent|progressive)", duration.lower()):
            duration_adjustment = " Persistent or progressive symptoms should be reviewed by a clinician."

        return {
            "severity": "LOW",
            "reason": "Non-urgent symptoms reported",
            "recommendation": (
                "Monitor symptoms and arrange routine medical follow-up if they persist."
                f"{age_adjustment}{duration_adjustment}"
            ),
            "symptoms_analyzed": symptoms,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        }

class SummarizationService:
    """Medical report summarization service"""
    
    @classmethod
    def summarize(cls, text: str) -> Dict[str, Any]:
        """
        Summarize medical report text
        
        Returns:
            {
                "summary": str,
                "key_findings": List[str],
                "abnormalities": List[str],
                "medications": List[str]
            }
        """
        text_lower = text.lower()
        
        # Extract key findings
        findings = []
        if "bp" in text_lower or "blood pressure" in text_lower:
            findings.append("Blood pressure mentioned")
        if "sugar" in text_lower or "glucose" in text_lower:
            findings.append("Blood sugar mentioned")
        if "medication" in text_lower or "prescribed" in text_lower:
            findings.append("Medications prescribed")
        if "fever" in text_lower or "temperature" in text_lower:
            findings.append("Fever/temperature mentioned")
        if "cough" in text_lower:
            findings.append("Cough reported")
        
        # Detect abnormalities
        abnormalities = []
        if "abnormal" in text_lower:
            abnormalities.append("Abnormal results detected")
        if "high" in text_lower or "elevated" in text_lower:
            abnormalities.append("Elevated values detected")
        if "low" in text_lower and not "follow low" in text_lower:
            abnormalities.append("Low values detected")
        
        # Extract medications (simple regex)
        medication_pattern = r'(\w+\s?\w*)\s?(?:mg|mcg|g|ml|tablet|capsule|injection)'
        medications = re.findall(medication_pattern, text_lower)
        
        cleaned = re.sub(r"\s+", " ", text).strip()
        summary = (
            "Structured extraction is limited to text explicitly present in the document. "
            f"{cleaned[:500]}"
        )
        
        return {
            "summary": summary,
            "key_findings": findings if findings else ["No specific findings extracted"],
            "abnormalities": abnormalities if abnormalities else ["No obvious abnormalities detected"],
            "medications": list(set(medications))[:5]  # Unique medications, max 5
        }

# Singleton instances
ocr_service = OCRService()
triage_service = TriageService()
summarization_service = SummarizationService()
