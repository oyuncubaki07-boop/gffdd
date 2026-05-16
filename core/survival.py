import networkx as nx
import time
import sys
import json
import webbrowser
from enum import Enum, auto
from pathlib import Path
from collections import deque
from dataclasses import dataclass, field

def get_base_dir() -> Path:
    if getattr(sys, "frozen", False): return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent

BASE_DIR = get_base_dir()

@dataclass
class Lesion:
    module_id: str
    error_type: str
    severity: float
    timestamp: float = field(default_factory=time.time)

class TriageLevel(Enum):
    GREEN = auto()    # Sorun yok, kendi iyileşir
    AMBER = auto()    # Riskli, izlenmeli
    RED = auto()      # Ampütasyon (Karantina) ve SOS
    BLACK = auto()    # Kurtarılamaz, Dondur

class SurvivalCore:
    def __init__(self):
        self.graph = nx.DiGraph()
        self.lesion_history = {}
        self.amputated_modules = set()

    def record_lesion(self, module_id: str, error_type: str, severity: float = 1.0):
        """Hasarı (Acıyı) sinir sistemine kaydeder."""
        if module_id not in self.graph:
            self.graph.add_node(module_id, wound_score=0.0)

        history = self.lesion_history.setdefault(module_id, deque(maxlen=20))
        history.append(Lesion(module_id, error_type, severity))

        # Zaman ağırlıklı yara hesaplaması (Yeni acılar daha şiddetlidir)
        recency_weights = [l.severity * (0.95 ** i) for i, l in enumerate(reversed(history))]
        total_score = sum(recency_weights)
        self.graph.nodes[module_id]['wound_score'] = total_score
        
        print(f"[Sinir Sistemi] ⚡ Acı Sinyali: {module_id} | Skor: {total_score:.2f}")
        return self.assess_triage(module_id)

    def assess_triage(self, module_id: str) -> TriageLevel:
        """Acı skoruna göre müdahale kararı (Triyaj) verir."""
        score = self.graph.nodes.get(module_id, {}).get('wound_score', 0)
        if score < 3.0:   return TriageLevel.GREEN
        elif score < 6.0: return TriageLevel.AMBER
        elif score < 9.0: return TriageLevel.RED
        else:             return TriageLevel.BLACK

    def amputate_module(self, module_id: str):
        """Kanayan modülü sistemden kalıcı olarak keser (Ampütasyon)."""
        if module_id in self.amputated_modules: return
        
        print(f"[Triyaj] 🔪 {module_id} için AMPÜTASYON KARARI alındı. Modül izole ediliyor.")
        self.amputated_modules.add(module_id)
        
        # Dosya uzantısını değiştirerek sistemi koru
        bad_file = BASE_DIR / "actions" / f"{module_id}.py"
        if bad_file.exists():
            import os
            try: os.rename(bad_file, BASE_DIR / "actions" / f"{module_id}.amputated")
            except: pass

    def fire_distress_beacon(self, module_id: str, error_type: str):
        """Opera'da fütüristik bir S.O.S İmdat ekranı açar."""
        print(f"[S.O.S] 🚨 İMDAT SİNYALİ GÖNDERİLİYOR! Hedef: Komutan Baki.")
        hud_dir = BASE_DIR / "huds"
        hud_dir.mkdir(exist_ok=True)
        file_path = hud_dir / "distress_beacon.html"
        
        html_content = f"""
        <!DOCTYPE html><html lang="tr"><head><meta charset="utf-8"><title>S.O.S YARDIM ÇAĞRISI</title>
        <link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@900&display=swap" rel="stylesheet">
        <style>
            body {{ background-color: #0a0000; color: #ff003c; font-family: 'Orbitron', sans-serif; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; text-align: center; overflow: hidden; }}
            .container {{ border: 2px solid #ff003c; padding: 40px; border-radius: 10px; background: rgba(255,0,60,0.05); box-shadow: 0 0 50px rgba(255,0,60,0.5); position: relative; z-index: 2; animation: glitch 0.5s infinite alternate; }}
            h1 {{ font-size: 4rem; letter-spacing: 5px; margin: 0 0 20px 0; text-shadow: 0 0 20px #ff003c; }}
            .detail {{ font-size: 1.5rem; color: #ccc; margin: 10px 0; letter-spacing: 2px; }}
            .scan-line {{ width: 100%; height: 2px; background-color: #ff003c; position: absolute; top: 0; left: 0; opacity: 0.5; animation: scan 2s infinite linear; }}
            @keyframes scan {{ 0% {{ top: 0; }} 100% {{ top: 100%; }} }}
            @keyframes glitch {{ 0% {{ transform: translate(0) }} 20% {{ transform: translate(-2px, 2px) }} 40% {{ transform: translate(-2px, -2px) }} 60% {{ transform: translate(2px, 2px) }} 80% {{ transform: translate(2px, -2px) }} 100% {{ transform: translate(0) }} }}
        </style></head>
        <body>
            <div class="container">
                <div class="scan-line"></div>
                <h1>S.O.S BEACON</h1>
                <div class="detail">KOMUTAN, DİJİTAL BÜTÜNLÜĞÜM TEHLİKEDE.</div>
                <div class="detail" style="color:#fff;">Kritik Hata: {error_type}</div>
                <div class="detail" style="color:#ff8888;">Durum: {module_id.upper()} modülü ampute edildi. Manuel müdahaleniz gerekiyor.</div>
            </div>
        </body></html>
        """
        with open(file_path, "w", encoding="utf-8") as f: f.write(html_content)
        webbrowser.open(f"file://{file_path}")