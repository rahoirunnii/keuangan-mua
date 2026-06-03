from flask import Flask, render_template, request, redirect, url_for, jsonify
import sqlite3

app = Flask(__name__)

# ========== DATABASE ==========
def init_db():
    conn = sqlite3.connect('finance.db')
    # Tabel transaksi
    conn.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tanggal TEXT,
            jenis TEXT,
            layanan TEXT,
            kategori TEXT,
            deskripsi TEXT,
            catatan TEXT,
            jumlah INTEGER
        )
    ''')
    # Tabel jadwal
    conn.execute('''
        CREATE TABLE IF NOT EXISTS jadwal (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tanggal TEXT,
            jam_mulai TEXT,
            customer TEXT,
            layanan TEXT,
            catatan TEXT
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# ========== TRANSAKSI ==========
def get_all_transactions():
    conn = sqlite3.connect('finance.db')
    conn.row_factory = sqlite3.Row
    data = conn.execute('SELECT * FROM transactions ORDER BY tanggal DESC').fetchall()
    conn.close()
    return [dict(row) for row in data]

def add_transaction(tanggal, jenis, layanan, kategori, deskripsi, catatan, jumlah):
    conn = sqlite3.connect('finance.db')
    conn.execute('''
        INSERT INTO transactions (tanggal, jenis, layanan, kategori, deskripsi, catatan, jumlah)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (tanggal, jenis, layanan, kategori, deskripsi, catatan, jumlah))
    conn.commit()
    conn.close()

def delete_transaction(id):
    conn = sqlite3.connect('finance.db')
    conn.execute('DELETE FROM transactions WHERE id = ?', (id,))
    conn.commit()
    conn.close()

# ========== JADWAL KALENDER ==========
def get_all_jadwal():
    conn = sqlite3.connect('finance.db')
    conn.row_factory = sqlite3.Row
    data = conn.execute('SELECT * FROM jadwal ORDER BY tanggal ASC, jam_mulai ASC').fetchall()
    conn.close()
    return [dict(row) for row in data]

def get_jadwal_by_tanggal(tanggal):
    conn = sqlite3.connect('finance.db')
    conn.row_factory = sqlite3.Row
    data = conn.execute('SELECT * FROM jadwal WHERE tanggal = ? ORDER BY jam_mulai ASC', (tanggal,)).fetchall()
    conn.close()
    return [dict(row) for row in data]

def add_jadwal(tanggal, jam_mulai, customer, layanan, catatan):
    jadwal_hari = get_jadwal_by_tanggal(tanggal)
    if len(jadwal_hari) >= 2:
        return False, "Hari ini sudah penuh (maksimal 2 klien)"
    
    jam_mulai_int = int(jam_mulai.replace(':', ''))
    for j in jadwal_hari:
        jam_existing = int(j['jam_mulai'].replace(':', ''))
        if abs(jam_mulai_int - jam_existing) < 300:
            return False, f"Jam bentrok dengan klien {j['customer']} jam {j['jam_mulai']}"
    
    conn = sqlite3.connect('finance.db')
    conn.execute('''
        INSERT INTO jadwal (tanggal, jam_mulai, customer, layanan, catatan)
        VALUES (?, ?, ?, ?, ?)
    ''', (tanggal, jam_mulai, customer, layanan, catatan))
    conn.commit()
    conn.close()
    return True, "Berhasil menambahkan jadwal"

def delete_jadwal(id):
    conn = sqlite3.connect('finance.db')
    conn.execute('DELETE FROM jadwal WHERE id = ?', (id,))
    conn.commit()
    conn.close()

# ========== ROUTES ==========
@app.route('/')
def index():
    transactions = get_all_transactions()
    return render_template('index.html', transactions=transactions)

@app.route('/tambah', methods=['POST'])
def tambah():
    jenis = request.form['jenis']
    
    if jenis == 'income':
        layanan = request.form.get('layanan', '')
        if layanan == '':
            layanan = 'Lainnya'
        add_transaction(
            request.form['tanggal'], jenis, layanan, '',
            request.form['deskripsi'], request.form.get('catatan', ''),
            int(request.form['jumlah'])
        )
    else:
        kategori = request.form.get('kategori', '')
        if kategori == '':
            kategori = 'Lainnya'
        add_transaction(
            request.form['tanggal'], jenis, '', kategori,
            request.form['deskripsi'], request.form.get('catatan', ''),
            int(request.form['jumlah'])
        )
    
    return redirect(url_for('index'))

@app.route('/hapus/<int:id>')
def hapus(id):
    delete_transaction(id)
    return redirect(url_for('index'))

@app.route('/api/stats')
def api_stats():
    transactions = get_all_transactions()
    income = sum(t['jumlah'] for t in transactions if t['jenis'] == 'income')
    expense = sum(t['jumlah'] for t in transactions if t['jenis'] == 'expense')
    
    monthly = {}
    for t in transactions:
        bulan = t['tanggal'][:7]
        if bulan not in monthly:
            monthly[bulan] = {'income': 0, 'expense': 0}
        monthly[bulan][t['jenis']] += t['jumlah']
    
    categories = {}
    for t in transactions:
        if t['jenis'] == 'expense' and t['kategori']:
            categories[t['kategori']] = categories.get(t['kategori'], 0) + t['jumlah']
    
    return jsonify({
        'income': income,
        'expense': expense,
        'profit': income - expense,
        'count': len(transactions),
        'monthly': monthly,
        'categories': categories
    })

@app.route('/api/jadwal')
def api_jadwal():
    return jsonify(get_all_jadwal())

@app.route('/api/jadwal/tambah', methods=['POST'])
def api_jadwal_tambah():
    data = request.get_json()
    success, msg = add_jadwal(
        data['tanggal'], data['jam_mulai'],
        data['customer'], data.get('layanan', ''),
        data.get('catatan', '')
    )
    return jsonify({'success': success, 'message': msg})

@app.route('/api/jadwal/hapus/<int:id>', methods=['DELETE'])
def api_jadwal_hapus(id):
    delete_jadwal(id)
    return jsonify({'success': True})

if __name__ == '__main__':
    app.run(host='0.0.0.0', debug=True)