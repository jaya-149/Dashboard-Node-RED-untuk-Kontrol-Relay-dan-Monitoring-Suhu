#!/usr/bin/env bash
# Ganti placeholder NIM pada topik -> NIM Anda.  Pakai: bash set_nim.sh 2211010123
[ -z "$1" ] && { echo "Pakai: bash set_nim.sh <NIM>"; exit 1; }
sed -i "s#iot/NIM#iot/$1#g" flow-pertemuan10.json esp32_kontrol/esp32_kontrol.ino iot_device.py
echo "Topik sekarang: iot/$1/..."
