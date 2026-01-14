# appx.py - Main application for managing cars across microservices
from flask import Flask, render_template, request, redirect, url_for, flash
import requests

app = Flask(__name__)
app.secret_key = "replace-with-secure-random-key"

# Microservice base URLs
MS1_URL = "http://localhost:5051"
MS2_URL = "http://localhost:5052"
MS3_URL = "http://localhost:5053"

def ms_base_url_for(ms_name):
    if not ms_name: return None
    s = ms_name.upper() # Paksa ke uppercase
    if s == "MS1": return MS1_URL
    if s == "MS2": return MS2_URL
    if s == "MS3": return MS3_URL
    return None

def safe_get(url, timeout=3):
    try:
        r = requests.get(url, timeout=timeout)
        if r.status_code == 404:
            return None # Kembalikan None agar terdeteksi "Record not found"
        r.raise_for_status()
        return r.json()
    except Exception as e:
        print(f"[WARN] GET {url} failed: {e}")
        return None # Jangan kembalikan [] jika untuk data tunggal

def safe_request(method, url, **kwargs):
    try:
        r = requests.request(method, url, timeout=5, **kwargs)
        r.raise_for_status()
        try: return r.json()
        except: return r.text
    except Exception as e:
        print(f"[ERROR] {method} {url}: {e}")
        return None

@app.route('/')
def index():
    rows1 = safe_get(f"{MS1_URL}/cars")
    rows2 = safe_get(f"{MS2_URL}/cars")
    rows3 = safe_get(f"{MS3_URL}/cars")
    return render_template("index.html", rows_ms1=rows1, rows_ms2=rows2, rows_ms3=rows3)

@app.route('/ms/<ms_name>')
def ms_view(ms_name):
    base = ms_base_url_for(ms_name)
    if not base:
        flash("Unknown microservice", "danger")
        return redirect(url_for('index'))
    rows = safe_get(f"{base}/cars")
    return render_template("indexms.html", rows=rows, servermana=ms_name.upper(), DB=('DB-B' if ms_name.lower()=='ms3' else 'DB-A'))

@app.route('/createcar/<ms_name>')
def createcar(ms_name):
    if not ms_base_url_for(ms_name):
        flash("Unknown microservice", "danger")
        return redirect(url_for('index'))
    return render_template("createcar.html", servermana=ms_name.upper())

@app.route('/createcarsave', methods=['POST'])
def createcarsave():
    ms = request.form.get('ms','MS1').upper()
    base = ms_base_url_for(ms)
    if not base:
        flash("Unknown target", "danger"); return redirect(url_for('index'))

    payload = {
        "carname": request.form.get('carName',''),
        "carbrand": request.form.get('carBrand',''),
        "carmodel": request.form.get('carModel',''),
        "carprice": request.form.get('carPrice',''),
        "description": request.form.get('description',''),
    }
    # include origin so other services know who originated the event
    payload_with_origin = dict(payload); payload_with_origin['origin'] = ms

    res = safe_request("POST", f"{base}/cars", json=payload_with_origin, headers={'Content-Type':'application/json'})
    if res is None:
        flash("Create failed", "danger")
    else:
        flash("Created", "success")
    return redirect(url_for('ms_view', ms_name=ms.lower()))

@app.route('/readcar/<ms_name>/<int:car_id>')
def readcar(ms_name, car_id):
    base = ms_base_url_for(ms_name)
    car = safe_get(f"{base}/cars/{car_id}")
    
    # Jika car adalah None atau kosong, tampilkan pesan error
    if not car:
        flash(f"Data mobil dengan ID {car_id} tidak ditemukan di {ms_name.upper()}. Pastikan sinkronisasi berhasil.", "danger")
        return redirect(url_for('ms_view', ms_name=ms_name.lower()))
        
    return render_template("readcar.html", car=car, servermana=ms_name.upper())

@app.route('/updatecar/<ms_name>/<int:car_id>')
def updatecar(ms_name, car_id):
    base = ms_base_url_for(ms_name)
    car = safe_get(f"{base}/cars/{car_id}")
    
    # JIKA CAR TIDAK DITEMUKAN, JANGAN LANJUT KE RENDER
    if not car or isinstance(car, list): 
        flash("Gagal mengambil data mobil untuk diedit.", "danger")
        return redirect(url_for('ms_view', ms_name=ms_name.lower()))
        
    return render_template("updatecar.html", car=car, servermana=ms_name.upper())

@app.route('/updatecarsave', methods=['POST'])
def updatecarsave():
    ms = request.form.get('ms').upper()
    car_id = request.form.get('id')
    base = ms_base_url_for(ms)

    # Ambil data dari form (Pastikan key sesuai dengan atribut 'name' di HTML)
    payload = {
        "carname": request.form.get('carname'), # Gunakan huruf kecil sesuai HTML baru
        "carbrand": request.form.get('carbrand'),
        "carmodel": request.form.get('carmodel'),
        "carprice": request.form.get('carprice'),
        "description": request.form.get('description'),
        "origin": ms
    }

    res = safe_request("PUT", f"{base}/cars/{car_id}", json=payload, headers={'Content-Type':'application/json'})
    
    if res:
        flash(f"Update di {ms} Berhasil!", "success")
    else:
        flash("Update Gagal di Microservice", "danger")
        
    return redirect(url_for('ms_view', ms_name=ms.lower()))

@app.route('/deletecar/<ms_name>/<int:car_id>')
def deletecar(ms_name, car_id):
    base = ms_base_url_for(ms_name)
    if not base:
        flash("Unknown microservice", "danger"); return redirect(url_for('index'))
    car = safe_get(f"{base}/cars/{car_id}")
    if not car:
        flash("Record not found", "warning"); return redirect(url_for('ms_view', ms_name=ms_name.lower()))
    return render_template("deletecar.html", car=car, servermana=ms_name.upper())

@app.route('/deletecarsave', methods=['POST'])
def deletecarsave():
    ms = request.form.get('ms','MS1').upper()
    car_id = request.form.get('id')
    base = ms_base_url_for(ms)
    if not (base and car_id):
        flash("Missing data", "danger"); return redirect(url_for('index'))
    res = safe_request("DELETE", f"{base}/cars/{car_id}")
    if res is None: flash("Delete failed","danger")
    else: flash("Deleted","success")
    return redirect(url_for('ms_view', ms_name=ms.lower()))

@app.route('/searchcar', methods=['GET','POST'])
def searchcar():
    if request.method == 'GET':
        return render_template("searchcar.html")
    q = request.form.get('q','').lower()
    results = []
    for base in (MS3_URL, MS1_URL, MS2_URL):
        rows = safe_get(f"{base}/cars")
        for r in rows:
            if any(q in str(r.get(k,'')).lower() for k in ('carname','carbrand','carmodel','description')):
                rc = dict(r); rc['_source'] = base
                results.append(rc)
    return render_template("searchcar.html", q=q, results=results)

if __name__ == '__main__':
    app.run(host='0.0.0.0', debug=True)
