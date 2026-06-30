"""
Context Engine — Niyet Skoru Motoru.

Aggregates multiple signals to produce a FinalSelectionConfidence score.
"""
from core.gesture_engine import GestureEngine
from core.app_profiler import AppProfiler
from services.accessibility_service import AccessibilityService

class ContextEngine:
    def __init__(self):
        self.gesture_engine = GestureEngine()
        self.accessibility = AccessibilityService()

    def record_press(self, x: float, y: float):
        self.gesture_engine.record_press(x, y)

    def record_move(self, x: float, y: float):
        self.gesture_engine.record_move(x, y)

    def evaluate_intent(self, x: float, y: float) -> tuple[float, str, str, str]:
        """
        Returns (confidence, gesture_type, uia_text, app_title).
        confidence >= 0.70 means user wants translation.
        """
        # 1. Gesture Analysis
        gest_conf, gest_type = self.gesture_engine.classify_release(x, y)

        # Eğer sadece tıklandıysa veya çok kısaysa boş ver (çift tık hariç)
        if gest_type == "CLICK" or gest_type == "JITTER":
            return 0.0, gest_type, "", ""

        # 2. Context Profiler
        app_title = AppProfiler.get_active_app()
        
        # Kendi penceremizse işlem yapma (pencere sürüklemeyi seçim sanmasın)
        if AppProfiler.is_own_window(app_title):
            return 0.0, "OWN_WINDOW", "", app_title
            
        if AppProfiler.is_blacklisted(app_title):
            return 0.0, "BLACKLISTED", "", app_title

        modifier = AppProfiler.get_confidence_modifier(app_title)

        # 3. Accessibility API
        uia_text = self.accessibility.extract_text(int(x), int(y))
        
        # MULTILINE_SELECT'e ekstra güven ver
        if gest_type == "MULTILINE_SELECT":
            gest_conf = max(gest_conf, 0.85)

        # Weighted Signal Aggregation
        final_confidence = gest_conf * modifier
        
        # Eğer UIAutomation imlecin altında temiz bir metin bulduysa niyet çok yüksektir
        if uia_text:
            final_confidence += 0.40

        return min(1.0, final_confidence), gest_type, uia_text, app_title
