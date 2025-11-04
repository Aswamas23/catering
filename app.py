import os
import logging
from flask import Flask, request, jsonify, abort
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import SQLAlchemyError
from flask_cors import CORS

# Basic logging setup
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)  # Enable CORS for cross-origin requests if frontend hosted separately

# Use environment variables for config (set these in your hosting environment)
DB_USERNAME = os.getenv('DB_USERNAME', 'your_mysql_username')
DB_PASSWORD = os.getenv('DB_PASSWORD', 'your_mysql_password')
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_NAME = os.getenv('DB_NAME', 'EliteEventsDB')

app.config['SQLALCHEMY_DATABASE_URI'] = f'mysql+pymysql://{DB_USERNAME}:{DB_PASSWORD}@{DB_HOST}/{DB_NAME}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Define models based on your tables
class Client(db.Model):
    __tablename__ = 'Clients'
    ClientID = db.Column(db.Integer, primary_key=True)
    FullName = db.Column(db.String(100), nullable=False)
    Email = db.Column(db.String(100), unique=True, nullable=False)
    Phone = db.Column(db.String(20), nullable=False)
    Address = db.Column(db.String(255))
    CreatedAt = db.Column(db.DateTime, server_default=db.func.now())

class Event(db.Model):
    __tablename__ = 'Events'
    EventID = db.Column(db.Integer, primary_key=True)
    ClientID = db.Column(db.Integer, db.ForeignKey('Clients.ClientID'), nullable=False)
    EventType = db.Column(db.Enum('Wedding', 'Corporate', 'Birthday', 'Other'), nullable=False)
    EventDate = db.Column(db.Date, nullable=False)
    NumberOfGuests = db.Column(db.Integer, nullable=False)
    AdditionalInfo = db.Column(db.Text)
    CreatedAt = db.Column(db.DateTime, server_default=db.func.now())

class Package(db.Model):
    __tablename__ = 'Packages'
    PackageID = db.Column(db.Integer, primary_key=True)
    PackageName = db.Column(db.String(50), nullable=False)
    Description = db.Column(db.Text)
    Price = db.Column(db.Numeric(10, 2), nullable=False)

class Booking(db.Model):
    __tablename__ = 'Bookings'
    BookingID = db.Column(db.Integer, primary_key=True)
    ClientID = db.Column(db.Integer, db.ForeignKey('Clients.ClientID'), nullable=False)
    PackageID = db.Column(db.Integer, db.ForeignKey('Packages.PackageID'), nullable=False)
    BookingDate = db.Column(db.Date, nullable=False)
    EventDate = db.Column(db.Date, nullable=False)
    NumberOfGuests = db.Column(db.Integer, nullable=False)
    SpecialRequirements = db.Column(db.Text)
    CreatedAt = db.Column(db.DateTime, server_default=db.func.now())

class Testimonial(db.Model):
    __tablename__ = 'Testimonials'
    TestimonialID = db.Column(db.Integer, primary_key=True)
    ClientID = db.Column(db.Integer, db.ForeignKey('Clients.ClientID'), nullable=False)
    Content = db.Column(db.Text, nullable=False)
    Rating = db.Column(db.Integer, nullable=False)
    CreatedAt = db.Column(db.DateTime, server_default=db.func.now())

# Utility function to commit session and handle errors
def commit_session():
    try:
        db.session.commit()
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f'Database error: {e}')
        abort(500, description="Database error")

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Not found"}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": str(error)}), 500

# ROUTES - Clients
@app.route('/clients', methods=['GET', 'POST'])
def clients():
    if request.method == 'GET':
        clients = Client.query.all()
        return jsonify([
            {
                'ClientID': c.ClientID,
                'FullName': c.FullName,
                'Email': c.Email,
                'Phone': c.Phone,
                'Address': c.Address
            } for c in clients
        ])
    if request.method == 'POST':
        data = request.json
        if not all(k in data for k in ('FullName', 'Email', 'Phone')):
            abort(400, 'Missing required fields')
        client = Client(
            FullName=data['FullName'],
            Email=data['Email'],
            Phone=data['Phone'],
            Address=data.get('Address')
        )
        db.session.add(client)
        commit_session()
        return jsonify({'ClientID': client.ClientID}), 201

@app.route('/clients/<int:id>', methods=['GET', 'PUT', 'DELETE'])
def client_by_id(id):
    client = Client.query.get_or_404(id)
    if request.method == 'GET':
        return jsonify({
            'ClientID': client.ClientID,
            'FullName': client.FullName,
            'Email': client.Email,
            'Phone': client.Phone,
            'Address': client.Address
        })
    if request.method == 'PUT':
        data = request.json
        for field in ['FullName', 'Email', 'Phone', 'Address']:
            if field in data:
                setattr(client, field, data[field])
        commit_session()
        return jsonify({'message': 'Client updated'})
    if request.method == 'DELETE':
        db.session.delete(client)
        commit_session()
        return jsonify({'message': 'Client deleted'})

# ROUTES - Events
@app.route('/events', methods=['GET', 'POST'])
def events():
    if request.method == 'GET':
        events = Event.query.all()
        return jsonify([{
            'EventID': e.EventID,
            'ClientID': e.ClientID,
            'EventType': e.EventType,
            'EventDate': e.EventDate.isoformat(),
            'NumberOfGuests': e.NumberOfGuests,
            'AdditionalInfo': e.AdditionalInfo
        } for e in events])
    if request.method == 'POST':
        data = request.json
        required = ['ClientID', 'EventType', 'EventDate', 'NumberOfGuests']
        if not all(k in data for k in required):
            abort(400, 'Missing required fields')
        event = Event(
            ClientID=data['ClientID'],
            EventType=data['EventType'],
            EventDate=data['EventDate'],
            NumberOfGuests=data['NumberOfGuests'],
            AdditionalInfo=data.get('AdditionalInfo')
        )
        db.session.add(event)
        commit_session()
        return jsonify({'EventID': event.EventID}), 201

@app.route('/events/<int:id>', methods=['GET', 'PUT', 'DELETE'])
def event_by_id(id):
    event = Event.query.get_or_404(id)
    if request.method == 'GET':
        return jsonify({
            'EventID': event.EventID,
            'ClientID': event.ClientID,
            'EventType': event.EventType,
            'EventDate': event.EventDate.isoformat(),
            'NumberOfGuests': event.NumberOfGuests,
            'AdditionalInfo': event.AdditionalInfo
        })
    if request.method == 'PUT':
        data = request.json
        for field in ['ClientID', 'EventType', 'EventDate', 'NumberOfGuests', 'AdditionalInfo']:
            if field in data:
                setattr(event, field, data[field])
        commit_session()
        return jsonify({'message': 'Event updated'})
    if request.method == 'DELETE':
        db.session.delete(event)
        commit_session()
        return jsonify({'message': 'Event deleted'})

# Similarly add routes for Packages, Bookings, Testimonials (not included here for brevity)...

if __name__ == '__main__':
    app.run(debug=False)  # Use production WSGI server like gunicorn instead
