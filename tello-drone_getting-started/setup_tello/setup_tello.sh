#!/bin/bash

# ====================================================================
# Automatisches Setup-Skript für DJI RoboMaster TT (Tello Talent)
# Betriebssystem: Linux Mint
# ====================================================================

# Fehler abfangen: Das Skript bricht ab, wenn ein Befehl fehlschlägt
set -e

echo "=== [1/5] Aktualisiere Systempaketquellen ==="
sudo apt update && sudo apt upgrade -y

echo "=== [2/5] Installiere Basis-Software (Python Tools & Thonny) ==="
sudo apt install python3-pip python3-venv thonny -y

echo "=== [3/5] Erstelle Projektverzeichnis und virtuelle Umgebung ==="
PROJECT_DIR="$HOME/tello_ai_project"
mkdir -p "$PROJECT_DIR"
cd "$PROJECT_DIR"

# Virtuelle Umgebung erstellen
python3 -m venv venv

# Aktivieren für die nachfolgenden Pip-Installationen
source venv/bin/activate

echo "=== [4/5] Installiere Python-Bibliotheken (Pip, OpenCV, Tello, TensorFlow) ==="
# Pip in der venv aktualisieren
pip install --upgrade pip

# Bibliotheken installieren
pip install djitellopy2 opencv-python tensorflow keras numpy

echo "=== [5/5] Deaktiviere Firewall für Drohnen-Kommunikation (UDP) ==="
sudo ufw disable

echo "===================================================================="
echo " SETUP ERFOLGREICH ABGESCHLOSSEN!"
echo "===================================================================="
echo "Dein Projektordner liegt unter: $PROJECT_DIR"
echo ""
echo "NÄCHSTE SCHRITTE FÜR DICH:"
echo "1. Starte Thonny im Anwendungsmenü oder über das Terminal ('thonny &')."
echo "2. Stelle den Interpreter um auf:"
echo "   $PROJECT_DIR/venv/bin/python3"
echo "3. Verbinde dein Laptop-WLAN mit der Tello-Drohne."
echo "4. Erstelle dein Python-Skript und fliege los!"
echo "===================================================================="