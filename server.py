from flask import Flask, render_template, jsonify, send_file, request
from flask_socketio import SocketIO, emit
import database
import logging
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret!'
socketio = SocketIO(app, cors_allowed_origins='*')

# Initialize DB
database.init_db()

# Store connected clients to map sid to mac
connected_clients = {}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/computers')
def get_computers():
    return jsonify(database.get_all_computers())

@app.route('/api/computer/<mac>')
def get_computer(mac):
    return jsonify(database.get_computer_details(mac))

@app.route('/download/client.py')
def download_client_py():
    if os.path.exists('client.py'):
        return send_file('client.py', as_attachment=True)
    return "File not found", 404

@app.route('/download/client.exe')
def download_client_exe():
    if os.path.exists('dist/client.exe'):
        return send_file('dist/client.exe', as_attachment=True)
    else:
        return "Ejecutable no disponible. Contacte al administrador para generarlo.", 404

@socketio.on('connect')
def handle_connect():
    logger.info('Client connected')

@socketio.on('disconnect')
def handle_disconnect():
    sid = request.sid
    if sid in connected_clients:
        mac = connected_clients[sid]
        logger.info(f'Client disconnected: {mac}')
        database.set_offline(mac)
        del connected_clients[sid]
        emit('update_dashboard', {'type': 'offline', 'mac': mac}, broadcast=True)

@socketio.on('register')
def handle_register(data):
    sid = request.sid
    mac = data.get('mac')
    if mac:
        logger.info(f'Registering client: {mac}')
        connected_clients[sid] = mac
        database.update_computer(data)
        # Notify dashboard
        emit('update_dashboard', {'type': 'update', 'data': data}, broadcast=True)

if __name__ == '__main__':
    print("Server running on http://192.16.0.5:5000")
    socketio.run(app, host='0.0.0.0', port=5000)
