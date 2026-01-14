from flask import Flask, jsonify, request
from peewee import *
from flask_restful import Resource, Api, reqparse
import requests
from playhouse.shortcuts import model_to_dict

app = Flask(__name__)
api = Api(app)

db = SqliteDatabase('../DB-A.db')

class BaseModel(Model):
    class Meta:
        database = db

class Car(BaseModel):
    carname = TextField()
    carbrand = TextField()
    carmodel = TextField()
    carprice = TextField()
    description = TextField()

def create_tables():
    with db:
        db.create_tables([Car])

# Parser untuk menangani input JSON
parser = reqparse.RequestParser()
parser.add_argument('carname', type=str)
parser.add_argument('carbrand', type=str)
parser.add_argument('carmodel', type=str)
parser.add_argument('carprice', type=str)
parser.add_argument('description', type=str)

# --- LOGIC REPLIKASI ---
REPLICA_URL = "http://localhost:5053/replicate"
REPL_TOKEN = "MS3-SECRET-2024"

def replicate_to_ms3(action, record_data):
    try:
        headers = {'Content-Type': 'application/json', 'X-REPL-TOKEN': REPL_TOKEN}
        payload = {'action': action, 'record': record_data}
        requests.post(REPLICA_URL, json=payload, headers=headers, timeout=3)
    except Exception as e:
        print(f"[WARN] Replikasi gagal: {e}")

class CarsList(Resource):
    def get(self):
        rows = Car.select()
        return [model_to_dict(r) for r in rows]

    def post(self):
        data = parser.parse_args()
        car = Car.create(**data)
        car_dict = model_to_dict(car)
        replicate_to_ms3('create', car_dict)
        return car_dict, 201

class CarItem(Resource):
    def get(self, car_id):
        try:
            return model_to_dict(Car.get_by_id(car_id))
        except Car.DoesNotExist:
            return {'message': 'not found'}, 404

    def put(self, car_id):
        data = parser.parse_args()
        try:
            car = Car.get_by_id(car_id)
            # Update hanya field yang dikirim
            if data['carname']: car.carname = data['carname']
            if data['carbrand']: car.carbrand = data['carbrand']
            if data['carmodel']: car.carmodel = data['carmodel']
            if data['carprice']: car.carprice = data['carprice']
            if data['description'] is not None: car.description = data['description']
            car.save()

            replicate_to_ms3('update', model_to_dict(car))
            return {'message': 'updated'}, 200
        except Car.DoesNotExist:
            return {'message': 'not found'}, 404

    def delete(self, car_id):
        try:
            car = Car.get_by_id(car_id)
            car.delete_instance()
            replicate_to_ms3('delete', {'id': car_id})
            return {'message': 'deleted'}, 200
        except Car.DoesNotExist:
            return {'message': 'not found'}, 404

api.add_resource(CarsList, '/cars')
api.add_resource(CarItem, '/cars/<int:car_id>')

if __name__ == '__main__':
    create_tables()
    app.run(host='0.0.0.0', port=5051, debug=True)