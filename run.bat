@off
echo Menjalankan Aplikasi Catatan...
:: Mengarahkan ke folder tempat kamu menyimpan app.py
:: Ganti path di bawah ini sesuai dengan lokasi foldermu jika berbeda
cd /d "%~dp0"

:: Menjalankan server Flask
python app.py
pause