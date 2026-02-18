from flask import Flask, request, render_template, url_for, flash, redirect
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, TextAreaField
from wtforms.fields import SelectField
from wtforms.validators import DataRequired, Email, EqualTo
from werkzeug.security import generate_password_hash, check_password_hash
import tensorflow as tf
from PIL import Image
import numpy as np
import io
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import os
from datetime import datetime

app = Flask(__name__)

app.config['SECRET_KEY'] = 'supersecretkey'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///site.db'

db = SQLAlchemy(app)

login_manager = LoginManager(app)
login_manager.login_view = 'login'

model = tf.keras.models.load_model('kvasir_model.h5')

class_names = ['dyed-lifted-polyps', 'dyed-resection-margins', 'esophagitis', 'normal-cecum', 'normal-pylorus', 'normal-z-line', 'polyps', 'ulcerative-colitis']

disease_info = {
    'dyed-lifted-polyps': 'Dyed-lifted polyps are colorectal polyps that have been lifted using dye-based techniques for removal. They are precancerous lesions.',
    'dyed-resection-margins': 'Dyed-resection margins refer to the edges of tissue removed during surgery, stained for assessment. Clean margins indicate successful removal.',
    'esophagitis': 'Esophagitis is inflammation of the esophagus, often caused by acid reflux, infections, or allergies. Symptoms include difficulty swallowing.',
    'normal-cecum': 'The cecum is the first part of the large intestine. Normal cecum appears healthy without abnormalities.',
    'normal-pylorus': 'The pylorus is the opening from the stomach to the duodenum. Normal pylorus functions properly for digestion.',
    'normal-z-line': 'The Z-line is the junction between esophagus and stomach. Normal Z-line is smooth and healthy.',
    'polyps': 'Polyps are abnormal tissue growths in the colon. They can be benign or precancerous and are removed during colonoscopy.',
    'ulcerative-colitis': 'Ulcerative colitis is a chronic inflammatory bowel disease affecting the colon. It causes ulcers and can lead to complications.'
}

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(20), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(60), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='patient')

    predictions = db.relationship('Prediction', backref='user', lazy=True)
    sent_messages = db.relationship('Message', foreign_keys='Message.sender_id', backref='sender', lazy=True)
    received_messages = db.relationship('Message', foreign_keys='Message.receiver_id', backref='receiver', lazy=True)

class Prediction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    prediction = db.Column(db.String(100), nullable=False)
    date_posted = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    date_posted = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    receiver_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class RegistrationForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    role = SelectField('Role', choices=[('patient', 'Patient'), ('doctor', 'Doctor')], validators=[DataRequired()])
    submit = SubmitField('Sign Up')

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

def preprocess_image(image_array):
    image = Image.fromarray(image_array).resize((64, 64))
    image = np.array(image)
    image = image / 255.0
    image = tf.constant(image, dtype=tf.float32)
    image = tf.expand_dims(image, axis=0)
    return image

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    return redirect(url_for('login'))

@app.route('/home')
@login_required
def home():
    try:
        role = current_user.role
        if role == 'patient':
            return redirect(url_for('dashboard'))
        elif role == 'doctor':
            return redirect(url_for('doctor_dashboard'))
        elif role == 'admin':
            return redirect(url_for('admin_dashboard'))
    except AttributeError:
        logout_user()
        return redirect(url_for('login'))
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    form = RegistrationForm()
    if form.validate_on_submit():
        hashed = generate_password_hash(form.password.data)
        user = User(username=form.username.data, email=form.email.data, password=hashed)
        user.role = form.role.data
        db.session.add(user)
        db.session.commit()
        flash('Your account has been created! You are now able to log in', 'success')
        return redirect(url_for('login'))
    return render_template('register.html', title='Register', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('home'))
        else:
            flash('Login Unsuccessful. Please check email and password', 'danger')
    return render_template('login.html', title='Login', form=form)

@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/dashboard', methods=['GET', 'POST'])
@login_required
def dashboard():
    prediction = None
    info = None
    if request.method == 'POST':
        file = request.files['file']
        if file:
            image = Image.open(io.BytesIO(file.read()))
            image_array = np.array(image)
            processed_image = preprocess_image(image_array)
            pred = model.predict(processed_image)
            predicted_class = class_names[np.argmax(pred)]
            print("Model prediction probabilities:", pred)
            print("Predicted class:", predicted_class)
            prediction = predicted_class
            info = disease_info.get(predicted_class, 'No information available.')
            # Grad-CAM
            conv_layer_name = 'conv2d_2'
            input_shape = model.input_shape[1:]
            input_tensor = tf.keras.Input(shape=input_shape)
            x = input_tensor
            conv_output = None
            for layer in model.layers:
                x = layer(x)
                if layer.name == conv_layer_name:
                    conv_output = x
            output_tensor = x
            combined_model = tf.keras.Model(inputs=input_tensor, outputs=[conv_output, output_tensor])
            with tf.GradientTape() as tape:
                conv_output, prediction_output = combined_model(processed_image)
                class_output = prediction_output[0, np.argmax(pred)]
            gradients = tape.gradient(class_output, conv_output)
            weights = tf.reduce_mean(gradients, axis=(0, 1, 2))
            cam = tf.reduce_sum(weights * conv_output[0], axis=-1)
            cam = tf.maximum(cam, 0)
            cam = cam / tf.reduce_max(cam)
            cam_resized = tf.image.resize(tf.expand_dims(cam, axis=-1), (image.height, image.width)).numpy().squeeze()
            fig, ax = plt.subplots()
            ax.imshow(image_array)
            ax.imshow(cam_resized, cmap='jet', alpha=0.5)
            ax.axis('off')
            static_dir = os.path.join(app.root_path, 'static')
            os.makedirs(static_dir, exist_ok=True)
            plt.savefig(os.path.join(static_dir, 'gradcam.png'))
            plt.close()
            # Save to DB
            pred_record = Prediction(prediction=predicted_class, user_id=current_user.id)
            db.session.add(pred_record)
            db.session.commit()
    # Get history
    history = Prediction.query.filter_by(user_id=current_user.id).order_by(Prediction.date_posted.desc()).all()
    return render_template('dashboard.html', prediction=prediction, info=info, history=history)

@app.route('/doctor_dashboard')
@login_required
def doctor_dashboard():
    if current_user.role != 'doctor':
        abort(403)
    patients = User.query.filter_by(role='patient').all()
    patient_data = {p.id: Prediction.query.filter_by(user_id=p.id).order_by(Prediction.date_posted.desc()).all() for p in patients}
    return render_template('doctor_dashboard.html', patients=patients, patient_data=patient_data)

@app.route('/admin_dashboard')
@login_required
def admin_dashboard():
    if current_user.role != 'admin':
        abort(403)
    users = User.query.all()
    user_data = {u.id: {
        'predictions': Prediction.query.filter_by(user_id=u.id).all(),
        'sent': Message.query.filter_by(sender_id=u.id).all(),
        'received': Message.query.filter_by(receiver_id=u.id).all()
    } for u in users}
    return render_template('admin_dashboard.html', users=users, user_data=user_data)

@app.route('/delete_user/<int:user_id>', methods=['POST'])
@login_required
def delete_user(user_id):
    if current_user.role != 'admin':
        abort(403)
    user = User.query.get_or_404(user_id)
    if user.username == 'admin':
        flash('Cannot delete admin user', 'danger')
        return redirect(url_for('admin_dashboard'))
    db.session.delete(user)
    db.session.commit()
    flash('User deleted successfully', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/send_message/<int:patient_id>', methods=['GET', 'POST'])
@login_required
def send_message(patient_id):
    if current_user.role != 'doctor':
        abort(403)
    patient = User.query.get_or_404(patient_id)
    if patient.role != 'patient':
        abort(404)
    if request.method == 'POST':
        message_content = request.form['message']
        msg = Message(content=message_content, sender_id=current_user.id, receiver_id=patient_id)
        db.session.add(msg)
        db.session.commit()
        flash('Message sent successfully', 'success')
        return redirect(url_for('doctor_dashboard'))
    return render_template('send_message.html', patient=patient)

if __name__ == '__main__':
    with app.app_context():
        db.drop_all()
        db.create_all()
        # Ensure role column exists
        inspector = db.inspect(db.engine)
        columns = [c['name'] for c in inspector.get_columns('user')]
        if 'role' not in columns:
            db.engine.execute('ALTER TABLE user ADD COLUMN role VARCHAR(20) DEFAULT "patient"')
        # Create default admin
        hashed = generate_password_hash('admin123')
        admin = User(username='admin', email='admin@example.com', password=hashed)
        admin.role = 'admin'
        db.session.add(admin)
        # Create sample patient
        patient_hashed = generate_password_hash('patient123')
        patient = User(username='patient1', email='patient@example.com', password=patient_hashed)
        patient.role = 'patient'
        db.session.add(patient)
        # Create sample doctor
        doctor_hashed = generate_password_hash('doctor123')
        doctor = User(username='doctor1', email='doctor@example.com', password=doctor_hashed)
        doctor.role = 'doctor'
        db.session.add(doctor)
        db.session.commit()
    app.run(debug=True)
