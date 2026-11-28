#!/usr/bin/env bash
# Instalasi semua kebutuhan di CachyOS (Arch). Jalankan: bash install_cachyos.sh
set -e
echo "==> Paket sistem"
sudo pacman -Syu --needed --noconfirm mosquitto nodejs npm python python-pip

echo "==> Konfigurasi Mosquitto (listener 1883, anonymous)"
if ! grep -q "^listener 1883" /etc/mosquitto/mosquitto.conf; then
  printf '\nlistener 1883\nallow_anonymous true\n' | sudo tee -a /etc/mosquitto/mosquitto.conf >/dev/null
fi
sudo systemctl enable --now mosquitto
sudo systemctl restart mosquitto

echo "==> npm global tanpa sudo"
mkdir -p ~/.npm-global
npm config set prefix ~/.npm-global
npm install -g node-red
case ":$PATH:" in *":$HOME/.npm-global/bin:"*) ;; *)
  echo 'Tambahkan ke PATH:'
  echo '  fish  : fish_add_path ~/.npm-global/bin'
  echo '  bash/zsh: echo '"'"'export PATH=$HOME/.npm-global/bin:$PATH'"'"' >> ~/.bashrc'
esac

echo "==> Python venv"
python -m venv venv
./venv/bin/pip install paho-mqtt

echo "Selesai. Lanjut baca README.md langkah 3."
