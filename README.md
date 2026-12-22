# OP Clicker Pro

Aplikasi desktop **Auto Clicker & Auto Paste** dengan tampilan modern bertema merah-putih.  
Saat ini masih berupa **UI preview** (tampilan saja, logika otomasi belum dihubungkan).

## Fitur (UI)

- **Home** — halaman profil dengan background video (`assets/video.mp4`).
- **Clicker** — pengaturan titik klik, mode klik (bergantian / bersamaan), cara klik (gerak kursor / tanpa gerak), interval & delay mulai.
- **Auto Paste** — pengaturan jeda kirim otomatis (Ctrl+V lalu Enter, berulang).
- **Settings** — opsi tampilan/perilaku (always on top, video background, konfirmasi stop) dan info hotkey.
- **About** — info versi aplikasi.

> Catatan: tombol Mulai/Stop dan hotkey F6 baru tampilan (belum berfungsi).

## Prasyarat

- Python 3.10+ (sudah termasuk Tkinter)
- [OpenCV](https://pypi.org/project/opencv-python/) untuk memutar video background

```bash
pip install opencv-python
```

## Cara Menjalankan

```bash
python ui.py
```

## Struktur Folder

```text
.
├── assets/
│   └── video.mp4   # video background tema
├── ui.py           # source UI utama (Tkinter)
└── README.md
```

## Status

🚧 **UI preview** — fondasi tampilan sudah jadi, integrasi logika auto clicker & auto paste menyusul.

## Lisensi

Belum ditentukan.
