import os, secrets, string
from datetime import datetime, date
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, abort, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE = os.path.abspath(os.path.dirname(__file__))
app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-local-secret-before-production")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(BASE, "alkay_rent_car.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024
app.config["UPLOAD_FOLDER"] = os.path.join(BASE, "uploads")
ALLOWED = {"png", "jpg", "jpeg", "webp", "pdf"}
db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), unique=True, nullable=False)
    phone = db.Column(db.String(40), nullable=False, default="")
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="customer") # customer, agency, admin
    approved = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    def set_password(self, p): self.password_hash = generate_password_hash(p)
    def check_password(self, p): return check_password_hash(self.password_hash, p)

class Car(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    agency_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    brand = db.Column(db.String(80), nullable=False)
    model = db.Column(db.String(80), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    city = db.Column(db.String(80), nullable=False)
    plate = db.Column(db.String(40), default="")
    fuel = db.Column(db.String(30), default="Diesel")
    gearbox = db.Column(db.String(30), default="Manuelle")
    category = db.Column(db.String(40), default="Citadine")
    seats = db.Column(db.Integer, default=5)
    price_day = db.Column(db.Float, nullable=False)
    next_oil_change = db.Column(db.Date, nullable=True)
    description = db.Column(db.Text, default="")
    approved = db.Column(db.Boolean, default=False)
    available = db.Column(db.Boolean, default=True)
    agency = db.relationship("User", foreign_keys=[agency_id])

class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    car_id = db.Column(db.Integer, db.ForeignKey("car.id"), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    customer_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(40), nullable=False)
    cin = db.Column(db.String(60), nullable=False)
    licence_number = db.Column(db.String(80), nullable=False)
    licence_expiry = db.Column(db.Date, nullable=False)
    total = db.Column(db.Float, nullable=False)
    deposit = db.Column(db.Float, nullable=False)
    commission = db.Column(db.Float, nullable=False)
    secret_code = db.Column(db.String(12), nullable=False, unique=True)
    payment_status = db.Column(db.String(30), default="demo_unpaid")
    status = db.Column(db.String(30), default="pending")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    customer = db.relationship("User", foreign_keys=[customer_id])
    car = db.relationship("Car", foreign_keys=[car_id])

class Inspection(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("booking.id"), nullable=False)
    kind = db.Column(db.String(20), nullable=False) # pickup, return, damage
    mileage = db.Column(db.Integer, nullable=False)
    fuel_level = db.Column(db.String(30), default="")
    notes = db.Column(db.Text, default="")
    customer_accepted = db.Column(db.Boolean, default=False)
    photos = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    booking = db.relationship("Booking", backref="inspections")

class AgencyDocument(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    agency_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    kind = db.Column(db.String(40), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(20), default="pending")

class Complaint(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    booking_id = db.Column(db.Integer, db.ForeignKey("booking.id"), nullable=True)
    subject = db.Column(db.String(160), nullable=False)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default="open")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

@login_manager.user_loader
def load_user(uid): return db.session.get(User, int(uid))

def role_required(*roles):
    def deco(fn):
        @wraps(fn)
        @login_required
        def wrapped(*a, **kw):
            if current_user.role not in roles: abort(403)
            if current_user.role == "agency" and not current_user.approved:
                flash("Votre compte agence attend la validation de l'administrateur.", "warning")
                return redirect(url_for("home"))
            return fn(*a, **kw)
        return wrapped
    return deco

def allowed_file(name):
    return "." in name and name.rsplit(".",1)[1].lower() in ALLOWED

@app.route("/")
def home():
    city = request.args.get("city","").strip()
    category = request.args.get("category","").strip()
    q = Car.query.filter_by(approved=True, available=True)
    if city: q = q.filter(Car.city.ilike(f"%{city}%"))
    if category: q = q.filter_by(category=category)
    return render_template("home.html", cars=q.order_by(Car.id.desc()).all(), city=city, category=category)

@app.route("/car/<int:car_id>")
def car_detail(car_id):
    car = Car.query.filter_by(id=car_id, approved=True).first_or_404()
    return render_template("car.html", car=car)

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        name=request.form.get("name","").strip(); email=request.form.get("email","").strip().lower()
        phone=request.form.get("phone","").strip(); password=request.form.get("password","")
        role=request.form.get("role","customer")
        if role not in ("customer","agency"): role="customer"
        if not name or not email or len(password)<8:
            flash("Veuillez remplir les champs. Mot de passe : 8 caractères minimum.", "danger")
        elif User.query.filter_by(email=email).first():
            flash("Cet e-mail est déjà utilisé.", "danger")
        else:
            u=User(name=name,email=email,phone=phone,role=role,approved=(role=="customer"))
            u.set_password(password); db.session.add(u); db.session.commit()
            flash("Compte créé. Les comptes agence doivent être validés par l'administrateur.", "success")
            login_user(u); return redirect(url_for("home"))
    return render_template("register.html")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        u=User.query.filter_by(email=request.form.get("email","").lower().strip()).first()
        if u and u.check_password(request.form.get("password","")):
            login_user(u); return redirect(url_for("dashboard"))
        flash("Identifiants incorrects.", "danger")
    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    logout_user(); return redirect(url_for("home"))

@app.route("/dashboard")
@login_required
def dashboard():
    if current_user.role=="admin": return redirect(url_for("admin"))
    if current_user.role=="agency": return redirect(url_for("agency"))
    bookings=Booking.query.filter_by(customer_id=current_user.id).order_by(Booking.id.desc()).all()
    return render_template("customer.html", bookings=bookings)

@app.route("/book/<int:car_id>", methods=["GET","POST"])
@role_required("customer")
def book(car_id):
    car=Car.query.filter_by(id=car_id,approved=True,available=True).first_or_404()
    if request.method=="POST":
        try:
            start=date.fromisoformat(request.form["start_date"]); end=date.fromisoformat(request.form["end_date"])
            expiry=date.fromisoformat(request.form["licence_expiry"])
            if start < date.today() or end < start: raise ValueError()
            days=(end-start).days+1
            total=days*car.price_day
            code="A"+"".join(secrets.choice(string.digits) for _ in range(4))
            while Booking.query.filter_by(secret_code=code).first(): code="A"+"".join(secrets.choice(string.digits) for _ in range(4))
            b=Booking(customer_id=current_user.id,car_id=car.id,start_date=start,end_date=end,
                customer_name=request.form["customer_name"].strip(),phone=request.form["phone"].strip(),
                cin=request.form["cin"].strip(),licence_number=request.form["licence_number"].strip(),
                licence_expiry=expiry,total=total,deposit=round(total*.30,2),commission=round(total*.09,2),
                secret_code=code,payment_status="demo_pending",status="awaiting_demo_payment")
            db.session.add(b); db.session.commit()
            return redirect(url_for("demo_pay",booking_id=b.id))
        except (ValueError,KeyError):
            flash("Dates invalides. Vérifiez les informations saisies.", "danger")
    return render_template("book.html",car=car)

@app.route("/demo-payment/<int:booking_id>", methods=["GET","POST"])
@role_required("customer")
def demo_pay(booking_id):
    b=Booking.query.filter_by(id=booking_id,customer_id=current_user.id).first_or_404()
    if request.method=="POST":
        # Explicit simulation only. No money is charged.
        b.payment_status="demo_paid"; b.status="confirmed_demo"; db.session.commit()
        flash("Paiement simulé uniquement. Aucun argent n'a été encaissé. Code de démo affiché dans votre espace client.", "success")
        return redirect(url_for("dashboard"))
    return render_template("demo_pay.html",booking=b)

@app.route("/agency")
@role_required("agency")
def agency():
    cars=Car.query.filter_by(agency_id=current_user.id).all()
    bookings=Booking.query.join(Car).filter(Car.agency_id==current_user.id).order_by(Booking.id.desc()).all()
    return render_template("agency.html",cars=cars,bookings=bookings)

@app.route("/agency/car/add", methods=["POST"])
@role_required("agency")
def add_car():
    try:
        car=Car(agency_id=current_user.id,brand=request.form["brand"].strip(),model=request.form["model"].strip(),
            year=int(request.form["year"]),city=request.form["city"].strip(),plate=request.form.get("plate","").strip(),
            fuel=request.form["fuel"],gearbox=request.form["gearbox"],category=request.form["category"],
            seats=int(request.form["seats"]),price_day=float(request.form["price_day"]),
            next_oil_change=date.fromisoformat(request.form["next_oil_change"]) if request.form.get("next_oil_change") else None,
            description=request.form.get("description",""))
        if car.price_day<=0: raise ValueError()
        db.session.add(car); db.session.commit()
        flash("Voiture ajoutée. Elle sera visible après validation par l'administrateur.", "success")
    except (ValueError,KeyError): flash("Données de voiture invalides.", "danger")
    return redirect(url_for("agency"))

@app.route("/agency/document", methods=["POST"])
@role_required("agency")
def upload_document():
    kind=request.form.get("kind","")
    f=request.files.get("file")
    if kind not in ("registre_commerce","patente","rib","carte_grise","assurance","visite_technique","vignette") or not f or not f.filename or not allowed_file(f.filename):
        flash("Document invalide. Formats autorisés : PDF, JPG, PNG, WEBP.", "danger"); return redirect(url_for("agency"))
    safe=secure_filename(f.filename); unique=f"{current_user.id}_{secrets.token_hex(6)}_{safe}"
    f.save(os.path.join(app.config["UPLOAD_FOLDER"],unique))
    db.session.add(AgencyDocument(agency_id=current_user.id,kind=kind,filename=unique)); db.session.commit()
    flash("Document chargé localement, en attente de vérification.", "success")
    return redirect(url_for("agency"))

@app.route("/agency/booking/<int:booking_id>/pickup", methods=["POST"])
@role_required("agency")
def pickup(booking_id):
    b=Booking.query.join(Car).filter(Booking.id==booking_id,Car.agency_id==current_user.id).first_or_404()
    if b.payment_status!="demo_paid": flash("Le paiement d'acompte n'est pas confirmé.", "danger")
    elif request.form.get("code","").upper()!=b.secret_code: flash("Code secret incorrect.", "danger")
    else:
        b.status="picked_up"; db.session.commit(); flash("Remise enregistrée (démo). Complétez l'état des lieux.", "success")
    return redirect(url_for("agency"))

@app.route("/agency/booking/<int:booking_id>/status", methods=["POST"])
@role_required("agency")
def booking_status(booking_id):
    b=Booking.query.join(Car).filter(Booking.id==booking_id,Car.agency_id==current_user.id).first_or_404()
    action=request.form.get("action")
    if action=="returned" and b.status=="picked_up": b.status="returned"
    elif action=="noshow" and b.status in ("confirmed_demo","awaiting_demo_payment"): b.status="no_show"
    else: flash("Transition de statut non autorisée.", "danger"); return redirect(url_for("agency"))
    db.session.commit(); flash("Statut mis à jour.", "success"); return redirect(url_for("agency"))

@app.route("/inspection/<int:booking_id>/<kind>", methods=["POST"])
@login_required
def inspection(booking_id,kind):
    if kind not in ("pickup","return","damage"): abort(404)
    b=Booking.query.get_or_404(booking_id)
    if current_user.id not in (b.customer_id,b.car.agency_id): abort(403)
    if kind=="pickup" and b.status!="picked_up": abort(400)
    if kind=="return" and b.status!="returned": abort(400)
    mileage=int(request.form.get("mileage",0))
    if mileage<0: flash("Kilométrage invalide.","danger"); return redirect(url_for("dashboard"))
    saved=[]
    for f in request.files.getlist("photos"):
        if f and f.filename and allowed_file(f.filename):
            name=f"{booking_id}_{kind}_{secrets.token_hex(5)}_{secure_filename(f.filename)}"
            f.save(os.path.join(app.config["UPLOAD_FOLDER"],name)); saved.append(name)
    ins=Inspection(booking_id=b.id,kind=kind,mileage=mileage,fuel_level=request.form.get("fuel_level",""),
        notes=request.form.get("notes",""),customer_accepted=(request.form.get("accepted")=="yes"),
        photos="|".join(saved))
    db.session.add(ins); db.session.commit()
    flash("Déclaration enregistrée localement.", "success"); return redirect(url_for("dashboard" if current_user.role=="customer" else "agency"))

@app.route("/complaint", methods=["POST"])
@login_required
def complaint():
    subject=request.form.get("subject","").strip(); message=request.form.get("message","").strip()
    if subject and message:
        db.session.add(Complaint(user_id=current_user.id,subject=subject,message=message)); db.session.commit()
        flash("Réclamation enregistrée.", "success")
    return redirect(url_for("dashboard"))

@app.route("/admin")
@role_required("admin")
def admin():
    users=User.query.order_by(User.id.desc()).all()
    cars=Car.query.order_by(Car.id.desc()).all()
    bookings=Booking.query.order_by(Booking.id.desc()).all()
    docs=AgencyDocument.query.order_by(AgencyDocument.id.desc()).all()
    complaints=Complaint.query.order_by(Complaint.id.desc()).all()
    return render_template("admin.html",users=users,cars=cars,bookings=bookings,docs=docs,complaints=complaints)

@app.route("/admin/approve/<kind>/<int:item_id>", methods=["POST"])
@role_required("admin")
def approve(kind,item_id):
    if kind=="agency":
        obj=User.query.filter_by(id=item_id,role="agency").first_or_404(); obj.approved=True
    elif kind=="car":
        obj=Car.query.get_or_404(item_id); obj.approved=True
    elif kind=="document":
        obj=AgencyDocument.query.get_or_404(item_id); obj.status="reviewed"
    elif kind=="complaint":
        obj=Complaint.query.get_or_404(item_id); obj.status="closed"
    else: abort(404)
    db.session.commit(); flash("Mise à jour effectuée.", "success"); return redirect(url_for("admin"))

@app.route("/uploads/<path:filename>")
@login_required
def private_upload(filename):
    # For this local MVP, any signed-in account can access uploaded files.
    # Production must enforce per-agency/admin authorization.
    return send_from_directory(app.config["UPLOAD_FOLDER"],filename)

@app.errorhandler(403)
def forbidden(e): return render_template("message.html",title="Accès refusé",message="Vous n'avez pas les droits nécessaires."),403
@app.errorhandler(404)
def missing(e): return render_template("message.html",title="Introuvable",message="Cette page ou ressource n'existe pas."),404

def seed():
    db.create_all()
    if not User.query.filter_by(email="admin@alkay.local").first():
        a=User(name="Administrateur ALKAY",email="admin@alkay.local",phone="",role="admin",approved=True)
        a.set_password("Admin12345!"); db.session.add(a)
    if not User.query.filter_by(email="agence@alkay.local").first():
        a=User(name="MZC CAR",email="agence@alkay.local",phone="0649747435",role="agency",approved=True)
        a.set_password("Agence12345!"); db.session.add(a); db.session.flush()
        samples=[
            Car(agency_id=a.id,brand="Dacia",model="Logan",year=2023,city="Casablanca",plate="DEMO-001",fuel="Diesel",gearbox="Manuelle",category="Berline",seats=5,price_day=220,next_oil_change=date(2026,12,15),description="Voiture économique et confortable.",approved=True),
            Car(agency_id=a.id,brand="Hyundai",model="i10",year=2022,city="Benslimane",plate="DEMO-002",fuel="Essence",gearbox="Manuelle",category="Citadine",seats=5,price_day=190,next_oil_change=date(2026,12,10),description="Citadine pratique pour la ville.",approved=True)
        ]; db.session.add_all(samples)
    db.session.commit()

if __name__=="__main__":
    os.makedirs(app.config["UPLOAD_FOLDER"],exist_ok=True)
    with app.app_context(): seed()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)), debug=False)
