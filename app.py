import os, sqlite3, secrets
from datetime import datetime
from functools import wraps
from urllib.parse import quote
from flask import Flask, g, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash

ROOT=os.path.dirname(os.path.abspath(__file__))
DB=os.path.join(ROOT,"joycelyns.db")
app=Flask(__name__)
app.secret_key=os.environ.get("SECRET_KEY","change-this-long-secret-before-launch")
WA="233541251248"
ADMIN_USER=os.environ.get("ADMIN_USERNAME","admin")
ADMIN_PASS=os.environ.get("ADMIN_PASSWORD","ChangeMe123!")

def get_db():
    if "db" not in g:
        g.db=sqlite3.connect(DB); g.db.row_factory=sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(_):
    conn=g.pop("db",None)
    if conn: conn.close()

def init_db():
    c=sqlite3.connect(DB)
    c.execute("""CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY, name TEXT, category TEXT,
      description TEXT, base_price REAL, image TEXT, sizes TEXT, active INTEGER DEFAULT 1)""")
    c.execute("""CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT, email TEXT UNIQUE,
      password TEXT, created_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, code TEXT UNIQUE, name TEXT,
      phone TEXT, address TEXT, items TEXT, total REAL, payment TEXT, status TEXT, created_at TEXT, user_id INTEGER)""")
    if c.execute("SELECT COUNT(*) FROM products").fetchone()[0]==0:
        girls=["Princess Dress","Floral Top & Skirt","Butterfly Outfit","Denim Dress","Sunflower Dress",
               "Pink Party Dress","Ankara Dress","Ruffle Dress","Casual Girls Set","Tulle Celebration Dress",
               "Heart Print Outfit","Summer Sundress","Bow Detail Dress","Rainbow Set","Little Star Dress",
               "Girls' Jeans Set","Floral Playsuit","Elegant Occasion Dress","Comfy Leggings Set","Pink Hoodie Set",
               "Pleated Skirt Set","Unicorn Outfit","Long Sleeve Dress","Velvet Party Dress","Everyday Girls Set"]
        boys=["Basketball Set","Embroidered Set","Burger Print Outfit","Smart Shirt & Shorts","Cartoon Bear Set",
              "Blue Polo Set","Denim Boys Outfit","African Print Set","Boys' Tracksuit","Striped Shirt Set",
              "Casual Shorts Set","Little Gentleman Suit","Graphic Tee Set","Cargo Outfit","Sporty Jersey Set",
              "Summer Shirt Set","Classic Waistcoat Set","Cotton Two-piece","Cool Hoodie Set","Everyday Boys Set",
              "Printed Shirt Set","Smart Casual Set","Long Sleeve Outfit","Boys' Jeans Set","Birthday Outfit"]
        for i,n in enumerate(girls):
            c.execute("INSERT INTO products(name,category,description,base_price,image,sizes) VALUES(?,?,?,?,?,?)",
              (n,"Girls","Lovely children's fashion. Confirm size and availability before ordering.",94+(i%7)*13,
               f"/static/item{(i%10)+1}.jpg","2-3 yrs, 4-5 yrs, 6-7 yrs, 8-11 yrs"))
        for i,n in enumerate(boys):
            c.execute("INSERT INTO products(name,category,description,base_price,image,sizes) VALUES(?,?,?,?,?,?)",
              (n,"Boys","Smart, comfortable style for every little occasion.",37+(i%8)*12,
               f"/static/item{((i+5)%10)+1}.jpg","2-3 yrs, 4-5 yrs, 6-7 yrs, 8-11 yrs"))
    c.commit(); c.close()

def selling(p): return round(float(p["base_price"])*1.05,2)
def admin_only(fn):
    @wraps(fn)
    def inner(*a,**k):
        if not session.get("admin"): return redirect(url_for("admin_login"))
        return fn(*a,**k)
    return inner

@app.context_processor
def common():
    cart=session.get("cart",{}); total=0
    for pid,qty in cart.items():
        p=get_db().execute("SELECT * FROM products WHERE id=?",(pid,)).fetchone()
        if p: total += selling(p)*qty
    return {"cart_count":sum(cart.values()),"cart_total":total,"selling":selling,"wa":WA}

@app.route("/")
def home():
    girls=get_db().execute("SELECT * FROM products WHERE active=1 AND category='Girls' LIMIT 5").fetchall()
    boys=get_db().execute("SELECT * FROM products WHERE active=1 AND category='Boys' LIMIT 5").fetchall()
    return render_template("home.html",girls=girls,boys=boys)

@app.route("/shop")
def shop():
    cat=request.args.get("category",""); q=request.args.get("q","").strip()
    sql="SELECT * FROM products WHERE active=1"; args=[]
    if cat in ("Girls","Boys"): sql+=" AND category=?"; args.append(cat)
    if q: sql+=" AND name LIKE ?"; args.append("%"+q+"%")
    products=get_db().execute(sql+" ORDER BY id",args).fetchall()
    return render_template("shop.html",products=products,cat=cat,q=q)

@app.route("/product/<int:pid>")
def product(pid):
    p=get_db().execute("SELECT * FROM products WHERE id=? AND active=1",(pid,)).fetchone()
    if not p: return "Product not found",404
    return render_template("product.html",p=p)

@app.route("/add/<int:pid>",methods=["POST"])
def add(pid):
    if not get_db().execute("SELECT id FROM products WHERE id=? AND active=1",(pid,)).fetchone(): return "Not found",404
    cart=session.get("cart",{}); key=str(pid)
    cart[key]=min(20,int(cart.get(key,0))+int(request.form.get("qty",1)))
    session["cart"]=cart; flash("Added to your cart.")
    return redirect(request.referrer or url_for("shop"))

@app.route("/cart")
def cart():
    rows=[]; total=0
    for pid,qty in session.get("cart",{}).items():
        p=get_db().execute("SELECT * FROM products WHERE id=?",(pid,)).fetchone()
        if p:
            line=selling(p)*qty; total+=line; rows.append((p,qty,line))
    return render_template("cart.html",rows=rows,total=total)

@app.route("/cart/update",methods=["POST"])
def cart_update():
    cart=session.get("cart",{})
    for pid,v in request.form.items():
        try:
            n=int(v)
            if n<1: cart.pop(pid,None)
            elif pid in cart: cart[pid]=min(n,20)
        except ValueError: pass
    session["cart"]=cart; return redirect(url_for("cart"))

@app.route("/checkout",methods=["GET","POST"])
def checkout():
    rows=[]; total=0
    for pid,qty in session.get("cart",{}).items():
        p=get_db().execute("SELECT * FROM products WHERE id=?",(pid,)).fetchone()
        if p:
            line=selling(p)*qty; total+=line; rows.append((p,qty,line))
    if not rows: return redirect(url_for("shop"))
    if request.method=="POST":
        name=request.form.get("name","").strip(); phone=request.form.get("phone","").strip()
        address=request.form.get("address","").strip(); pay=request.form.get("payment","WhatsApp")
        if not all([name,phone,address]): flash("Please fill in all delivery details.","error")
        else:
            desc="; ".join(f"{p['name']} x{qty}" for p,qty,_ in rows)
            code="JC"+secrets.token_hex(4).upper()
            get_db().execute("INSERT INTO orders(code,name,phone,address,items,total,payment,status,created_at,user_id) VALUES(?,?,?,?,?,?,?,?,?,?)",
              (code,name,phone,address,desc,round(total,2),pay,"Pending",datetime.utcnow().isoformat(timespec="minutes"),session.get("uid")))
            get_db().commit(); session["cart"]={}
            if pay=="WhatsApp":
                msg=quote(f"Hello Joycelyn's Collections. My order is {code}. {desc}. Total GH₵{total:.2f}. Name: {name}; phone: {phone}; address: {address}.")
                return redirect("https://wa.me/"+WA+"?text="+msg)
            flash("Order recorded. Moolre live payment is not configured yet. Please contact us on WhatsApp.","error")
            return redirect(url_for("order",code=code))
    return render_template("checkout.html",rows=rows,total=total)

@app.route("/track",methods=["GET","POST"])
def track():
    if request.method=="POST": return redirect(url_for("order",code=request.form.get("code","").strip().upper()))
    return render_template("track.html")

@app.route("/order/<code>")
def order(code):
    o=get_db().execute("SELECT * FROM orders WHERE code=?",(code.upper(),)).fetchone()
    return render_template("order.html",o=o)

@app.route("/register",methods=["GET","POST"])
def register():
    if request.method=="POST":
        name=request.form.get("name","").strip(); email=request.form.get("email","").strip().lower(); pw=request.form.get("password","")
        if len(pw)<8: flash("Password must be at least 8 characters.","error")
        else:
            try:
                get_db().execute("INSERT INTO users(name,email,password,created_at) VALUES(?,?,?,?)",(name,email,generate_password_hash(pw),datetime.utcnow().isoformat()))
                get_db().commit(); u=get_db().execute("SELECT * FROM users WHERE email=?",(email,)).fetchone()
                session["uid"]=u["id"]; session["name"]=u["name"]; return redirect(url_for("account"))
            except sqlite3.IntegrityError: flash("Email already registered.","error")
    return render_template("auth.html",mode="register")

@app.route("/login",methods=["GET","POST"])
def login():
    if request.method=="POST":
        u=get_db().execute("SELECT * FROM users WHERE email=?",(request.form.get("email","").lower(),)).fetchone()
        if u and check_password_hash(u["password"],request.form.get("password","")):
            session["uid"]=u["id"]; session["name"]=u["name"]; return redirect(url_for("account"))
        flash("Incorrect email or password.","error")
    return render_template("auth.html",mode="login")

@app.route("/logout")
def logout(): session.clear(); return redirect(url_for("home"))

@app.route("/account")
def account():
    if not session.get("uid"): return redirect(url_for("login"))
    orders=get_db().execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC",(session["uid"],)).fetchall()
    return render_template("account.html",orders=orders)

@app.route("/admin",methods=["GET","POST"])
def admin_login():
    if request.method=="POST":
        if request.form.get("username")==ADMIN_USER and request.form.get("password")==ADMIN_PASS:
            session["admin"]=True; return redirect(url_for("dashboard"))
        flash("Incorrect admin login.","error")
    return render_template("admin_login.html")

@app.route("/admin/dashboard")
@admin_only
def dashboard():
    d=get_db(); products=d.execute("SELECT * FROM products ORDER BY id").fetchall()
    orders=d.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 50").fetchall()
    stats=d.execute("SELECT COUNT(*) n,COALESCE(SUM(total),0) sales FROM orders").fetchone()
    return render_template("admin.html",products=products,orders=orders,stats=stats)

@app.route("/admin/product/<int:pid>",methods=["POST"])
@admin_only
def edit_product(pid):
    try:
        base=float(request.form["base_price"])
        get_db().execute("UPDATE products SET name=?,category=?,base_price=?,image=?,description=? WHERE id=?",
          (request.form["name"],request.form["category"],base,request.form["image"],request.form["description"],pid))
        get_db().commit(); flash("Product updated.")
    except Exception: flash("Could not update product.","error")
    return redirect(url_for("dashboard"))

@app.route("/admin/order/<int:oid>",methods=["POST"])
@admin_only
def edit_order(oid):
    status=request.form.get("status")
    if status in ["Pending","Confirmed","Processing","Shipped","Delivered","Cancelled"]:
        get_db().execute("UPDATE orders SET status=? WHERE id=?",(status,oid)); get_db().commit()
    return redirect(url_for("dashboard"))

@app.route("/admin/logout")
def admin_logout(): session.pop("admin",None); return redirect(url_for("home"))

@app.route("/about")
def about(): return render_template("info.html",title="About Us",body="Joycelyn's Collections — Fashion for Every Child. Lovely styles, affordable prices and delivery across Ghana.")
@app.route("/contact")
def contact(): return render_template("info.html",title="Contact Us",body="Call or WhatsApp 0541251248 for product enquiries, sizing, orders and delivery support.")
@app.route("/faq")
def faq(): return render_template("info.html",title="Frequently Asked Questions",body="How do I order? Add products to your cart and checkout. How do I pay? WhatsApp payment confirmation is available; Moolre integration is pending. How do I track? Use the order tracking code.")
@app.route("/policies")
def policies(): return render_template("info.html",title="Our Policies",body="Please confirm sizes, availability, delivery fees and payment details with the shop before completing your order. Returns are handled case by case.")

if __name__=="__main__":
    init_db()
    app.run(host="0.0.0.0",port=int(os.environ.get("PORT",5000)),debug=os.environ.get("FLASK_DEBUG")=="1")
