"""
Gesture Engine — Advanced Gesture Classification.
"""
import math
import time

class Point:
    def __init__(self, x: float, y: float, t: float):
        self.x = x
        self.y = y
        self.t = t

class GestureEngine:
    def __init__(self):
        self._points = []
        self._last_click_time = 0.0
        self._last_click_pos = (0.0, 0.0)

    def record_press(self, x: float, y: float):
        self._points = [Point(x, y, time.perf_counter())]

    def record_move(self, x: float, y: float):
        """Metin seçiminde gürültüyü azaltmak için noktaları örnekleyerek kaydeder."""
        if not self._points:
            return
        
        last = self._points[-1]
        dist_sq = (x - last.x)**2 + (y - last.y)**2
        # Yüksek DPI farelerdeki titreşimi engellemek için sadece >5px hareketleri kaydet
        if dist_sq > 25:
            self._points.append(Point(x, y, time.perf_counter()))

    def classify_release(self, x: float, y: float) -> tuple[float, str]:
        """
        Matematiksel Jest Analizi:
        Döndürür: (confidence, gesture_type)
        Güven Skoru (confidence): 0.0 ile 1.0 arasındadır. 1.0 kesinlikle metin seçimidir.
        """
        if not self._points:
            return 0.0, "UNKNOWN"

        self._points.append(Point(x, y, time.perf_counter()))
        
        if len(self._points) < 2:
            now = time.perf_counter()
            dist = math.hypot(x - self._last_click_pos[0], y - self._last_click_pos[1])
            if now - self._last_click_time < 0.5 and dist < 20:
                self._last_click_time = 0.0  # Çift tık algılandı, sıfırla
                return 0.95, "DOUBLE_CLICK"
                
            self._last_click_time = now
            self._last_click_pos = (x, y)
            return 0.0, "CLICK"

        # 1. Bounding Box & Reversals Analysis
        xs = [p.x for p in self._points]
        ys = [p.y for p in self._points]
        
        width = max(xs) - min(xs)
        height = max(ys) - min(ys)
        
        x_reversals = 0
        for i in range(1, len(xs) - 1):
            dx1 = xs[i] - xs[i-1]
            dx2 = xs[i+1] - xs[i]
            if dx1 * dx2 < 0:
                x_reversals += 1

        total_path = 0.0
        for i in range(1, len(self._points)):
            p1, p2 = self._points[i-1], self._points[i]
            total_path += math.hypot(p2.x - p1.x, p2.y - p1.y)

        start, end = self._points[0], self._points[-1]
        euclidean = math.hypot(end.x - start.x, end.y - start.y)

        if total_path == 0:
            return 0.9, "CLICK"
            
        straightness = euclidean / total_path

        # 2. Metric: Zaman ve Mesafe Analizi
        duration = end.t - start.t
        if duration > 4.0: 
            return 0.2, "SLOW_DRAG"

        if euclidean < 15: 
            return 0.0, "JITTER"

        # 3. Sınıflandırma Mantığı
        if height > 20 and x_reversals >= 1:
            confidence = min(1.0, straightness + 0.5)
            return confidence, "MULTILINE_SELECT"
            
        if width > 0 and height > 0 and (width / height) > 8:
            confidence = min(1.0, straightness + 0.3)
            return confidence, "TEXT_SELECTION" # HORIZONTAL_SELECT

        if straightness > 0.85:
            return straightness, "TEXT_SELECTION"
            
        confidence = max(0.0, straightness)
        return confidence, "PANNING_OR_DRAWING"
