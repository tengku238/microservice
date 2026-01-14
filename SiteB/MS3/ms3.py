# ms3.py - Site B (Backup/Read Only)
from flask import Flask, jsonify, request
from peewee import *
from flask_restful import Resource, Api

app = Flask(__name__)
api = Api(app)

db = SqliteDatabase('../DB-B.db')
REPL_TOKEN = "MS3-SECRET-2024"

class BaseModel(Model):
    class Meta:
        database = db

class TBCarsWeb(BaseModel):
    id = IntegerField(primary_key=True) # Paksa ID dari Site A masuk ke sini
    carname = TextField()
    carbrand = TextField()
    carmodel = TextField()
    carprice = TextField()
    description = TextField()

def create_tables():
    with db:
        db.create_tables([TBCarsWeb])

# --- ENDPOINT REPLIKASI (PENTING) ---
@app.route('/replicate', methods=['POST'])
def replicate():
    # 1. Cek Token Keamanan
    token = request.headers.get('X-REPL-TOKEN')
    if token != "MS3-SECRET-2024":
        return {"error": "Unauthorized Access"}, 401

    # 2. Baca Data
    data = request.get_json()
    action = data.get('action')
    record = data.get('record')

    try:
        if action == 'create' or action == 'update':
            # Gunakan REPLACE agar jika ID sudah ada, ia akan diupdate
            # Jika ID belum ada, ia akan dibuat dengan ID tersebut
            TBCarsWeb.replace(
                id=record['id'], 
                carname=record['carname'],
                carbrand=record['carbrand'],
                carmodel=record['carmodel'],
                carprice=record['carprice'],
                description=record['description']
            ).execute()
        
        elif action == 'delete':
            TBCarsWeb.delete().where(TBCarsWeb.id == record['id']).execute()
            
        return {"status": "synced"}, 200
    except Exception as e:
        return {"error": str(e)}, 500

class CAR(Resource):
    def get(self):
        # Read Only untuk user biasa
        rows = TBCarsWeb.select()
        return jsonify([
            {
                'id': r.id, 'carname': r.carname, 
                'carbrand': r.carbrand, 'carmodel': r.carmodel,
                'carprice': r.carprice, 'description': r.description
            } for r in rows
        ])

# Tambahkan class ini di ms3.py sebelum bagian api.add_resource

class CarItem(Resource):
    def get(self, car_id):
        try:
            row = TBCarsWeb.get_by_id(car_id)
            return jsonify({
                'id': row.id,
                'carname': row.carname,
                'carbrand': row.carbrand,
                'carmodel': row.carmodel,
                'carprice': row.carprice,
                'description': row.description
            })
        except TBCarsWeb.DoesNotExist:
            return {'message': 'not found'}, 404

    # Blokir metode PUT (Update)
    def put(self, car_id):
        return {"error": "MS3 is Read-Only. Update not allowed."}, 403

    # Blokir metode DELETE
    def delete(self, car_id):
        return {"error": "MS3 is Read-Only. Delete not allowed."}, 403

# Update bagian add_resource di paling bawah
api.add_resource(CAR, '/cars')
api.add_resource(CarItem, '/cars/<int:car_id>') # BARIS PENTING INI HARUS ADA

if __name__ == '__main__':
    create_tables()
    app.run(host='0.0.0.0', port=5053, debug=True)