from flask import Flask, render_template, request, redirect, url_for
from datetime import datetime
import json
import os

app = Flask(__name__)
DATA_FILE = 'logs.json'

# Kamus bulan (Spasi ekstra dihapus agar parsing akurat)
BULAN_INDO = {
    "01": "Jan", "02": "Feb", "03": "Mar", "04": "Apr",
    "05": "Mei", "06": "Jun", "07": "Jul", "08": "Agu",
    "09": "Sep", "10": "Okt", "11": "Nov", "12": "Des"
}
BULAN_ENG = {
    "01": "Jan", "02": "Feb", "03": "Mar", "04": "Apr",
    "05": "May", "06": "Jun", "07": "Jul", "08": "Aug", 
    "09": "Sep", "10": "Oct", "11": "Nov", "12": "Dec"
}

def get_waktu_sekarang_eng():
    now = datetime.now()
    tgl = now.strftime("%d")
    bln_angka = now.strftime("%m")
    thn = now.strftime("%y")
    jam_menit_detik = now.strftime("%H:%M:%S")
    bln_nama = BULAN_ENG.get(bln_angka, bln_angka)
    return f"{tgl}-{bln_nama}-{thn} {jam_menit_detik}"

def get_waktu_sekarang_indo():
    now = datetime.now()
    tgl = now.strftime("%d")
    bln_angka = now.strftime("%m")
    thn = now.strftime("%y")
    jam_menit_detik = now.strftime("%H:%M:%S")
    bln_nama = BULAN_INDO.get(bln_angka, bln_angka)
    return f"{tgl}-{bln_nama}-{thn} {jam_menit_detik}"

def parse_waktu_indo(waktu_str):
    """Mengubah string waktu '15-Jun-26 16:05:12' menjadi objek datetime untuk sorting/filter"""
    try:
        parts = waktu_str.strip().split(" ")
        date_part = [p for p in parts if '-' in p][0]
        time_part = [p for p in parts if ':' in p][0]
        
        dmy = date_part.split("-")
        tgl = dmy[0].strip()
        bln_nama = dmy[1].strip()
        thn = "20" + dmy[2].strip()
        
        bln_map = {v: k for k, v in BULAN_INDO.items()}
        bln_angka = bln_map.get(bln_nama, "01")
        
        dt_str = f"{thn}-{bln_angka}-{tgl} {time_part}"
        return datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S")
    except Exception:
        return datetime.min

def load_logs():
    if not os.path.exists(DATA_FILE):
        return []
    with open(DATA_FILE, 'r') as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []

def save_logs(logs):
    with open(DATA_FILE, 'w') as f:
        json.dump(logs, f, indent=4)

@app.route('/')
def index():
    logs = load_logs()
    
    # 1. Ambil parameter Filter & Sort dari URL
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    sort_by = request.args.get('sort_by', 'waktu_desc')
    
    filtered_logs = []
    for log in logs:
        log_date = parse_waktu_indo(log.get('waktu', ''))
        
        # 2. Logika Filter Tanggal
        if date_from:
            dt_from = datetime.strptime(date_from, "%Y-%m-%d")
            if log_date < dt_from:
                continue
        if date_to:
            dt_to = datetime.strptime(date_to, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
            if log_date > dt_to:
                continue
                
        filtered_logs.append((log_date, log))
        
    # 3. Logika Sorting
    if sort_by == 'waktu_asc':
        filtered_logs.sort(key=lambda x: x[0])
    elif sort_by == 'penelpon_asc':
        filtered_logs.sort(key=lambda x: x[1]['penelpon'].lower())
    elif sort_by == 'penelpon_desc':
        filtered_logs.sort(key=lambda x: x[1]['penelpon'].lower(), reverse=True)
    else: # Default: waktu_desc (Terbaru di atas)
        filtered_logs.sort(key=lambda x: x[0], reverse=True)
        
    logs_to_display = [item[1] for item in filtered_logs]
    
    # Hitung statistik (tetap dari total keseluruhan log, bukan yang sedang difilter)
    tgl_hari_ini = datetime.now().strftime("%d-") + BULAN_INDO.get(datetime.now().strftime("%m"), datetime.now().strftime("%m"))
    total_hari_ini = sum(1 for log in logs if log.get('waktu', '').startswith(tgl_hari_ini))
    butuh_tindakan = sum(1 for log in logs if log.get('status') in ['Perlu Telepon Balik', 'Ada Tugas'])

    # Kirim juga variabel filter ke template agar nilai input form tidak hilang saat di-submit
    return render_template('index.html', 
                           logs=logs_to_display, 
                           total=total_hari_ini, 
                           tugas=butuh_tindakan,
                           date_from=date_from,
                           date_to=date_to,
                           sort_by=sort_by)

@app.route('/add_log', methods=['POST'])
def add_log():
    waktu_sekarang = get_waktu_sekarang_indo() or get_waktu_sekarang_eng()
    penelpon = request.form.get('penelpon') or '🚨 Panggilan Darurat / Draft'
    deskripsi = request.form.get('deskripsi') or 'Belum ada catatan detail.'
    status = request.form.get('status') or 'Selesai'

    new_log = {
        "id": int(datetime.now().timestamp()),
        "waktu": waktu_sekarang,
        "penelpon": penelpon,
        "deskripsi": deskripsi,
        "status": status
    }

    logs = load_logs()
    logs.append(new_log)
    save_logs(logs)
    return redirect(url_for('index'))

# Perbaikan sintaks route: <int:log_id> bukan [int:log_id]
@app.route('/edit_log/<int:log_id>', methods=['POST'])
def edit_log(log_id):
    logs = load_logs()
    for log in logs:
        if log.get('id') == log_id:
            log['penelpon'] = request.form.get('penelpon') or 'Anonim'
            log['deskripsi'] = request.form.get('deskripsi') or '-'
            log['status'] = request.form.get('status') or 'Selesai'
            break
    save_logs(logs)
    return redirect(url_for('index'))

# Perbaikan sintaks route
@app.route('/ubah_status/<int:log_id>/<string:status_baru>')
def ubah_status(log_id, status_baru):
    logs = load_logs()
    for log in logs:
        if log.get('id') == log_id:
            log['status'] = status_baru
            break
    save_logs(logs)
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)