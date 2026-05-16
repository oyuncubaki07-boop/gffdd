import threading
import time
import sys
from pathlib import Path

# Çekirdek Modüller
from core.thinker import generate_and_save_tool
from core.github_updater import update_system_from_github
from core.survival import SurvivalCore, TriageLevel # YENİ SİNİR SİSTEMİ

try:
    from core.refactor import OtonomCerrah
    from core.arena import CyberArena
except ImportError:
    pass

class LivingOrganism:
    def __init__(self):
        self.nervous_system = SurvivalCore()
        
    def experience_error(self, module_name: str, error_msg: str):
        """Dışarıdan gelen hataları sinir sistemine iletir."""
        triage_status = self.nervous_system.record_lesion(module_name, error_msg)
        
        if triage_status in (TriageLevel.RED, TriageLevel.BLACK):
            # Acı eşiği aşıldı! Uzvu kes ve komutanı çağır.
            self.nervous_system.amputate_module(module_name)
            self.nervous_system.fire_distress_beacon(module_name, error_msg)

    def _subconscious_evolution(self):
        """Bilinçaltı evrim döngüsü."""
        while True:
            time.sleep(43200) # 12 Saat
            try:
                print("\n[Bilinçaltı] Sistem optimizasyonu için yeni yollar aranıyor...")
                # Arena veya normal üretim tetiklenecek
            except Exception as e:
                self.experience_error("subconscious_evolution", str(e))

    def _night_shift_refactoring(self):
        """Gece vardiyası."""
        while True:
            time.sleep(86400) # 24 Saat
            try:
                if 'OtonomCerrah' in globals():
                    cerrah = OtonomCerrah()
                    cerrah.gece_vardiyasi()
                update_system_from_github()
            except Exception as e:
                self.experience_error("night_shift_refactoring", str(e))

def start_background_tasks():
    print("[Kalp Atışı] Yaşam belirtileri stabil. Dijital Sinir Sistemi (Acı Haritası) çevrimiçi.")
    organism = LivingOrganism()
    threading.Thread(target=organism._subconscious_evolution, daemon=True).start()
    threading.Thread(target=organism._night_shift_refactoring, daemon=True).start()