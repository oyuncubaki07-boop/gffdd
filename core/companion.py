import sys
import time
from pathlib import Path
import pygetwindow as gw
from PyQt5.QtWidgets import QApplication, QLabel, QWidget
from PyQt5.QtCore import Qt, QTimer, QPoint, QPropertyAnimation, QEasingCurve
from PyQt5.QtGui import QMovie

def get_base_dir() -> Path:
    if getattr(sys, "frozen", False): return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent

BASE_DIR = get_base_dir()

class DigitalCompanion(QWidget):
    def __init__(self):
        super().__init__()
        # Şeffaf, Çerçevesiz ve Her Zaman Üstte Kalan Hayalet Pencere
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # Jarvis'in Animasyonu (Sprite)
        self.sprite = QLabel(self)
        gif_path = BASE_DIR / "jarvis_idle.gif"
        
        if gif_path.exists():
            self.movie = QMovie(str(gif_path))
            self.sprite.setMovie(self.movie)
            self.movie.start()
        else:
            self.sprite.setText("🤖") # GIF yoksa geçici emoji
            self.sprite.setStyleSheet("font-size: 50px; color: #00f3ff;")
            
        self.resize(150, 150)
        self.current_target_window = None
        self.energy = 100 # Biyoritim başlangıcı

        # Pencere Takip Radarı (Her 500ms'de bir çalışır)
        self.tracker = QTimer()
        self.tracker.timeout.connect(self.latch_to_active_window)
        self.tracker.start(500)

        # Enerji Tüketim Döngüsü (Yorulma)
        self.biorhythm = QTimer()
        self.biorhythm.timeout.connect(self.drain_energy)
        self.biorhythm.start(60000) # Dakikada bir enerji düşer

    def drain_energy(self):
        """Jarvis çalıştıkça yorulur ve uyku moduna geçer."""
        if self.energy > 0:
            self.energy -= 2
        
        if self.energy <= 20:
            self.sprite.setStyleSheet("font-size: 50px; color: #ff0000;") # Yorulunca kırmızı olur
            # Gelecekte buraya 'uyuma' animasyonu eklenecek
            
    def latch_to_active_window(self):
        """Aktif pencereyi (Örn: Opera) bulur ve onun köşesine zıplar."""
        try:
            active = gw.getActiveWindow()
            # Kendi penceresine, Windows görev çubuğuna veya masaüstüne yapışmasını engelle
            if active and active.title and "Jarvis" not in active.title and "Program Manager" not in active.title:
                
                # Hedef pencere değiştiyse yumuşak geçiş (Animasyon) yap
                if self.current_target_window != active.title:
                    self.current_target_window = active.title
                    
                    # Pencerenin sağ alt köşesinin biraz üstüne otur
                    target_x = active.right - 180
                    target_y = active.bottom - 180
                    
                    # Ekran dışına taşmayı engelle
                    target_x = max(0, target_x)
                    target_y = max(0, target_y)
                    
                    self.animate_movement(target_x, target_y)
        except Exception as e:
            pass # Pencereler arası hızlı geçişte oluşabilecek anlık hataları yoksay

    def animate_movement(self, x, y):
        """Bir pencereden diğerine uçarak gitme efekti."""
        self.anim = QPropertyAnimation(self, b"pos")
        self.anim.setEndValue(QPoint(x, y))
        self.anim.setDuration(600) # 0.6 saniyede uçar
        self.anim.setEasingCurve(QEasingCurve.Type.OutBounce) # Zıplayarak durur
        self.anim.start()
        self.show()

def spawn_companion():
    """Bağımsız bir süreç olarak dijital dostu masaüstüne çağırır."""
    app = QApplication(sys.argv)
    pet = DigitalCompanion()
    pet.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    spawn_companion()