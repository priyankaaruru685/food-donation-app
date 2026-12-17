import os

from flask import Flask, render_template, request, redirect, url_for, session, flash, Response
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.secret_key = os.environ["FLASK_SECRET_KEY"]

# -------------------------------------------
# PostgreSQL Configuration
# -------------------------------------------
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ["DATABASE_URL"]
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# -------------------------------------------
# Database Models
# -------------------------------------------
class Donation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    donor = db.Column(db.String(100))
    phone = db.Column(db.String(20))  # New field
    food = db.Column(db.String(100))
    quantity = db.Column(db.String(100))  # Includes units
    location = db.Column(db.String(100))
    status = db.Column(db.String(50), default='Pending')


class Volunteer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    availability = db.Column(db.String(100))
    skills = db.Column(db.Text)

# -------------------------------------------
# Static Pages
# -------------------------------------------
@app.route('/')
def home():
    return render_template('home.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/donors')
def donors():
    return render_template('donors.html')

@app.route('/volunteers')
def volunteers():
    return render_template('volunteers.html')

# -------------------------------------------
# Donation Routes
# -------------------------------------------
@app.route('/donate', methods=['GET', 'POST'])
def donate():
    if request.method == 'POST':
        donor = request.form['donor']
        phone = request.form['phone']
        food = request.form['food']
        quantity_value = request.form['quantity']
        unit = request.form['unit']
        quantity = f"{quantity_value} {unit}"
        location = request.form['location']

        new_donation = Donation(
            donor=donor,
            phone=phone,
            food=food,
            quantity=quantity,
            location=location
        )
        db.session.add(new_donation)
        db.session.commit()

        return render_template('thankyou.html', name=donor)

    return render_template('donate.html')

@app.route('/view')
def view_donations():
    donations = Donation.query.all()
    return render_template('view.html', donations=donations)

# -------------------------------------------
# Volunteer Routes
# -------------------------------------------
@app.route('/volunteer')
def volunteer_form():
    return render_template('volunteer_form.html')

@app.route('/submit_volunteer', methods=['POST'])
def submit_volunteer():
    name = request.form['name']
    email = request.form['email']
    phone = request.form['phone']
    availability = request.form['availability']
    skills = request.form['skills']

    new_volunteer = Volunteer(
        name=name,
        email=email,
        phone=phone,
        availability=availability,
        skills=skills
    )
    db.session.add(new_volunteer)
    db.session.commit()

    return render_template('volunteer_thankyou.html', name=name)

@app.route('/view_volunteers')
def view_volunteers():
    volunteers = Volunteer.query.all()
    return render_template('view_volunteers.html', volunteers=volunteers)

# -------------------------------------------
# Export Routes
# -------------------------------------------
@app.route('/export_donations')
def export_donations():
    donations = Donation.query.all()

    def generate():
        data = [['Donor', 'Phone', 'Food', 'Quantity', 'Location']]
        data += [[d.donor, d.phone, d.food, d.quantity, d.location] for d in donations]
        for row in data:
            yield ','.join(row) + '\n'

    return Response(generate(), mimetype='text/csv',
                    headers={"Content-Disposition": "attachment; filename=donations.csv"})

@app.route('/export_volunteers')
def export_volunteers():
    volunteers = Volunteer.query.all()

    def generate():
        data = [['Name', 'Email', 'Phone', 'Availability', 'Skills']]
        data += [[v.name, v.email, v.phone, v.availability, v.skills] for v in volunteers]
        for row in data:
            yield ','.join(row) + '\n'

    return Response(generate(), mimetype='text/csv',
                    headers={"Content-Disposition": "attachment; filename=volunteers.csv"})

# -------------------------------------------
# Admin Login and Dashboard
# -------------------------------------------
@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        # Basic authentication (can be replaced with DB or env vars)
        if username == os.environ["ADMIN_USERNAME"] and password == os.environ["ADMIN_PASSWORD"]:
            session['admin_logged_in'] = True
            return redirect(url_for('admin'))
        else:
            flash('Invalid credentials. Please try again.')

    return render_template('admin_login.html')

@app.route('/logout')
def logout():
    session.pop('admin_logged_in', None)
    return redirect(url_for('admin_login'))

@app.route('/admin')
def admin():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    
    donations = Donation.query.all()
    return render_template('admin.html', donations=donations)

@app.route('/admin/view_pending')
def view_pending():
    pending_donations = Donation.query.filter_by(status='Pending').all()
    return render_template('view.html', donations=pending_donations)

@app.route('/update_status/<int:id>', methods=['POST'])
def update_status(id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    donation = Donation.query.get_or_404(id)
    donation.status = request.form['status']
    db.session.commit()
    return redirect(url_for('admin'))

@app.route("/fundraiser")
def fundraiser():
    return render_template("fundraiser.html")

# -------------------------------------------
# Run the App
# -------------------------------------------

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
