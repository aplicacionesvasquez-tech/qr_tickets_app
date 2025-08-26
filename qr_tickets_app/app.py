from flask import Flask, render_template, request, redirect, url_for, send_file, jsonify
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func
import qrcode
import io
import uuid
import datetime

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///tickets.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Modelo de Ticket
class Ticket(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(64), unique=True, nullable=False)  # UUID
    nombre = db.Column(db.String(120), nullable=False)
    tipo = db.Column(db.String(20), nullable=False)  # VIP o General
    usado = db.Column(db.Boolean, default=False, nullable=False)
    creado_en = db.Column(db.DateTime, default=datetime.datetime.utcnow, nullable=False)
    usado_en = db.Column(db.DateTime, nullable=True)

    def as_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "nombre": self.nombre,
            "tipo": self.tipo,
            "usado": self.usado,
            "creado_en": self.creado_en.isoformat(),
            "usado_en": self.usado_en.isoformat() if self.usado_en else None
        }

@app.before_first_request
def init_db():
    db.create_all()

@app.route('/')
def index():
    tickets = Ticket.query.order_by(Ticket.id.desc()).all()
    # estadísticas simples
    total = Ticket.query.count()
    total_vip = Ticket.query.filter_by(tipo='VIP').count()
    total_gen = Ticket.query.filter_by(tipo='General').count()
    usados = Ticket.query.filter_by(usado=True).count()
    return render_template('index.html', tickets=tickets, total=total, total_vip=total_vip, total_gen=total_gen, usados=usados)

@app.route('/crear', methods=['POST'])
def crear_ticket():
    nombre = request.form.get('nombre', '').strip()
    tipo = request.form.get('tipo', 'General')
    if tipo not in ['VIP', 'General']:
        tipo = 'General'
    if not nombre:
        return "Nombre requerido", 400
    code = uuid.uuid4().hex
    t = Ticket(code=code, nombre=nombre, tipo=tipo)
    db.session.add(t)
    db.session.commit()
    return redirect(url_for('index'))

@app.route('/qr/<int:ticket_id>')
def qr(ticket_id):
    ticket = Ticket.query.get_or_404(ticket_id)
    # El QR incluye una URL directa de validación para que cualquier escáner abra la página
    validate_url = f"{request.host_url.rstrip('/')}/validar?code={ticket.code}"
    img = qrcode.make(validate_url)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return send_file(buf, mimetype='image/png')

@app.route('/validar')
def validar_page():
    # Página de resultado de validación (cuando abren la URL desde el QR)
    code = request.args.get('code', '')
    if not code:
        return render_template('validar.html', status="INVALID", mensaje="Código no provisto.", data=None)
    ticket = Ticket.query.filter_by(code=code).first()
    if not ticket:
        return render_template('validar.html', status="INVALID", mensaje="Ticket no encontrado.", data=None)
    if ticket.usado:
        return render_template('validar.html', status="USED", mensaje=f"Ticket YA USADO ({ticket.tipo}).", data=ticket)
    # Si no está usado, marcamos como usado automáticamente en esta ruta (acceso desde QR)
    ticket.usado = True
    ticket.usado_en = datetime.datetime.utcnow()
    db.session.commit()
    return render_template('validar.html', status="OK", mensaje=f"Ticket VÁLIDO ({ticket.tipo}). ¡Bienvenido!", data=ticket)

@app.route('/scan')
def scan_page():
    # Página de escaneo con cámara (solo staff)
    return render_template('scan.html')

# API para el escáner interno (no marca auto a menos que se pida)
@app.post('/api/checkin')
def api_checkin():
    data = request.get_json(silent=True) or {}
    code = data.get('code', '')
    mark = bool(data.get('mark', True))  # por defecto hace check-in
    ticket = Ticket.query.filter_by(code=code).first()
    if not ticket:
        return jsonify({"ok": False, "status": "INVALID", "message": "Ticket no encontrado"}), 404
    if ticket.usado:
        return jsonify({"ok": False, "status": "USED", "message": f"Ticket ya fue usado el {ticket.usado_en} ({ticket.tipo})", "ticket": ticket.as_dict()}), 200
    if mark:
        ticket.usado = True
        ticket.usado_en = datetime.datetime.utcnow()
        db.session.commit()
    return jsonify({"ok": True, "status": "OK", "message": f"Ticket válido ({ticket.tipo})", "ticket": ticket.as_dict()}), 200

@app.get('/api/tickets')
def api_list():
    q = Ticket.query.order_by(Ticket.id.desc()).all()
    return jsonify([t.as_dict() for t in q])

if __name__ == '__main__':
    app.run(debug=True)
