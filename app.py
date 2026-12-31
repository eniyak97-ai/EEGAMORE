import os
from datetime import datetime, timedelta
from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, get_jwt_identity, jwt_required
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func
from werkzeug.security import generate_password_hash, check_password_hash

load_dotenv()
app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})
app.config["SQLALCHEMY_DATABASE_URI"] = (
    f"mysql+pymysql://{os.getenv('DB_USER','root')}:{os.getenv('DB_PASSWORD','')}"
    f"@{os.getenv('DB_HOST','localhost')}/{os.getenv('DB_NAME','eegamora')}?charset=utf8mb4"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY", "change-this-development-secret")
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=8)
db = SQLAlchemy(app)
jwt = JWTManager(app)

class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum("donor", "receiver", "admin"), nullable=False)
    phone = db.Column(db.String(30))
    organization = db.Column(db.String(160))
    location = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Donation(db.Model):
    __tablename__ = "donations"
    id = db.Column(db.Integer, primary_key=True)
    donor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    food_name = db.Column(db.String(160), nullable=False)
    category = db.Column(db.String(80), nullable=False)
    quantity = db.Column(db.Float, nullable=False)
    unit = db.Column(db.String(30), default="servings")
    description = db.Column(db.Text)
    pickup_location = db.Column(db.String(255), nullable=False)
    available_until = db.Column(db.DateTime)
    status = db.Column(db.Enum("available", "requested", "completed", "expired"), default="available")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    donor = db.relationship("User", foreign_keys=[donor_id])

class FoodRequest(db.Model):
    __tablename__ = "food_requests"
    id = db.Column(db.Integer, primary_key=True)
    donation_id = db.Column(db.Integer, db.ForeignKey("donations.id"), nullable=False)
    receiver_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    requested_quantity = db.Column(db.Float, nullable=False)
    message = db.Column(db.Text)
    status = db.Column(db.Enum("pending", "approved", "rejected", "completed"), default="pending")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    donation = db.relationship("Donation")
    receiver = db.relationship("User", foreign_keys=[receiver_id])

def fail(message, status=400):
    return jsonify({"success": False, "message": message}), status

def user_json(u):
    return {"id":u.id,"name":u.name,"email":u.email,"role":u.role,
            "phone":u.phone,"organization":u.organization,"location":u.location}

def donation_json(d):
    return {"id":d.id,"donor_id":d.donor_id,"donor_name":d.donor.name,
            "food_name":d.food_name,"category":d.category,"quantity":d.quantity,
            "unit":d.unit,"description":d.description,"pickup_location":d.pickup_location,
            "available_until":d.available_until.isoformat() if d.available_until else None,
            "status":d.status,"created_at":d.created_at.isoformat()}

def request_json(r):
    return {"id":r.id,"donation_id":r.donation_id,"food_name":r.donation.food_name,
            "receiver_id":r.receiver_id,"receiver_name":r.receiver.name,
            "requested_quantity":r.requested_quantity,"message":r.message,
            "status":r.status,"created_at":r.created_at.isoformat()}

def current_user():
    return db.session.get(User, int(get_jwt_identity()))

@app.get("/")
def home():
    return jsonify({"project":"EEGAMORA API","status":"running","health":"/api/health"})

@app.get("/api/health")
def health():
    try:
        db.session.execute(db.text("SELECT 1"))
        return jsonify({"success":True,"api":"online","database":"connected"})
    except Exception as exc:
        return jsonify({"success":False,"api":"online","database":"not connected","detail":str(exc)}),503

@app.post("/api/auth/register")
def register():
    x=request.get_json(silent=True) or {}
    if not all(x.get(k) for k in ("name","email","password","role")):
        return fail("name, email, password and role are required")
    if x["role"] not in ("donor","receiver"): return fail("role must be donor or receiver")
    if len(x["password"]) < 8: return fail("password must contain at least 8 characters")
    email=x["email"].strip().lower()
    if User.query.filter_by(email=email).first(): return fail("email already registered",409)
    u=User(name=x["name"].strip(),email=email,password_hash=generate_password_hash(x["password"]),
           role=x["role"],phone=x.get("phone"),organization=x.get("organization"),location=x.get("location"))
    db.session.add(u); db.session.commit()
    return jsonify({"success":True,"user":user_json(u),"access_token":create_access_token(identity=str(u.id))}),201

@app.post("/api/auth/login")
def login():
    x=request.get_json(silent=True) or {}; email=(x.get("email") or "").strip().lower()
    u=User.query.filter_by(email=email).first()
    if not u or not check_password_hash(u.password_hash,x.get("password") or ""):
        return fail("invalid email or password",401)
    return jsonify({"success":True,"user":user_json(u),"access_token":create_access_token(identity=str(u.id))})

@app.get("/api/auth/me")
@jwt_required()
def me():
    u=current_user()
    return jsonify({"success":True,"user":user_json(u)}) if u else fail("user not found",404)

@app.post("/api/donations")
@jwt_required()
def add_donation():
    u=current_user(); x=request.get_json(silent=True) or {}
    if not u or u.role!="donor": return fail("donor account required",403)
    if not all(x.get(k) not in (None,"") for k in ("food_name","category","quantity","pickup_location")):
        return fail("food_name, category, quantity and pickup_location are required")
    try:
        qty=float(x["quantity"])
        until=datetime.fromisoformat(x["available_until"]) if x.get("available_until") else None
        if qty<=0: return fail("quantity must be greater than zero")
    except (ValueError,TypeError): return fail("invalid quantity or available_until")
    d=Donation(donor_id=u.id,food_name=x["food_name"],category=x["category"],quantity=qty,
               unit=x.get("unit","servings"),description=x.get("description"),
               pickup_location=x["pickup_location"],available_until=until)
    db.session.add(d); db.session.commit()
    return jsonify({"success":True,"donation":donation_json(d)}),201

@app.get("/api/donations")
def donations():
    q=Donation.query
    status=request.args.get("status","available")
    if status!="all": q=q.filter_by(status=status)
    if request.args.get("category"): q=q.filter(Donation.category.ilike(f"%{request.args['category']}%"))
    if request.args.get("search"):
        term=f"%{request.args['search']}%"
        q=q.filter(db.or_(Donation.food_name.ilike(term),Donation.pickup_location.ilike(term)))
    return jsonify({"success":True,"donations":[donation_json(d) for d in q.order_by(Donation.created_at.desc()).all()]})

@app.get("/api/donations/mine")
@jwt_required()
def my_donations():
    u=current_user()
    if not u or u.role!="donor": return fail("donor account required",403)
    rows=Donation.query.filter_by(donor_id=u.id).all()
    return jsonify({"success":True,"donations":[donation_json(d) for d in rows]})

@app.post("/api/requests")
@jwt_required()
def add_request():
    u=current_user(); x=request.get_json(silent=True) or {}
    if not u or u.role!="receiver": return fail("receiver account required",403)
    try: d=db.session.get(Donation,int(x.get("donation_id"))); qty=float(x.get("requested_quantity"))
    except (ValueError,TypeError): return fail("donation_id and requested_quantity are required")
    if not d or d.status!="available": return fail("donation is not available",404)
    if qty<=0 or qty>d.quantity: return fail("requested quantity must be positive and within available quantity")
    r=FoodRequest(donation_id=d.id,receiver_id=u.id,requested_quantity=qty,message=x.get("message"))
    d.status="requested"; db.session.add(r); db.session.commit()
    return jsonify({"success":True,"food_request":request_json(r)}),201

@app.get("/api/requests/mine")
@jwt_required()
def my_requests():
    u=current_user()
    if not u or u.role!="receiver": return fail("receiver account required",403)
    rows=FoodRequest.query.filter_by(receiver_id=u.id).order_by(FoodRequest.created_at.desc()).all()
    return jsonify({"success":True,"requests":[request_json(r) for r in rows]})

@app.get("/api/requests/for-my-donations")
@jwt_required()
def incoming_requests():
    u=current_user()
    if not u or u.role!="donor": return fail("donor account required",403)
    rows=FoodRequest.query.join(Donation).filter(Donation.donor_id==u.id).all()
    return jsonify({"success":True,"requests":[request_json(r) for r in rows]})

@app.patch("/api/requests/<int:request_id>")
@jwt_required()
def update_request(request_id):
    u=current_user(); r=db.session.get(FoodRequest,request_id); x=request.get_json(silent=True) or {}
    if not r: return fail("request not found",404)
    if not u or u.role!="donor" or r.donation.donor_id!=u.id: return fail("only the donation owner can update this request",403)
    status=x.get("status")
    if status not in ("approved","rejected","completed"): return fail("status must be approved, rejected or completed")
    r.status=status
    r.donation.status={"approved":"requested","rejected":"available","completed":"completed"}[status]
    db.session.commit()
    return jsonify({"success":True,"food_request":request_json(r)})

@app.get("/api/analytics/summary")
@jwt_required()
def analytics():
    u=current_user()
    if not u or u.role!="admin": return fail("admin account required",403)
    return jsonify({"success":True,"total_users":User.query.count(),
        "total_donations":Donation.query.count(),
        "available_donations":Donation.query.filter_by(status="available").count(),
        "completed_donations":Donation.query.filter_by(status="completed").count(),
        "total_quantity_listed":float(db.session.query(func.coalesce(func.sum(Donation.quantity),0)).scalar() or 0)})

@app.errorhandler(404)
def missing(_): return jsonify({"success":False,"message":"endpoint not found"}),404

@app.errorhandler(500)
def server_error(_):
    db.session.rollback()
    return jsonify({"success":False,"message":"internal server error"}),500

if __name__=="__main__":
    app.run(host="0.0.0.0",port=int(os.getenv("PORT",5000)),debug=True)
