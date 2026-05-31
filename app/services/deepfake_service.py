import random
from uuid import UUID


class DummyDeepfakeDetector:
    METHOD_NAME = "dummy_detector_v1"

    def detect(self, video_id: UUID) -> dict:
        """
        Dummy detector untuk lab pipeline.
        Menghasilkan label dan confidence secara acak — bukan analisis visual nyata.
        """
        label = random.choice(["fake", "real"])
        confidence = round(random.uniform(0.70, 0.98), 4)

        if label == "fake":
            explanation = (
                "Dummy detector mendeteksi indikasi manipulasi pada frame video. "
                "Ini adalah prediksi awal untuk kebutuhan pipeline lab, bukan analisis visual nyata."
            )
        else:
            explanation = (
                "Dummy detector tidak menemukan indikasi manipulasi pada frame video. "
                "Ini adalah prediksi awal untuk kebutuhan pipeline lab, bukan analisis visual nyata."
            )

        return {
            "video_id": str(video_id),
            "label": label,
            "confidence": confidence,
            "method": self.METHOD_NAME,
            "explanation": explanation,
        }


deepfake_detector = DummyDeepfakeDetector()
