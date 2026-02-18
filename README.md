# Gastrointestinal Endoscopy Image Classification Flask App

A Flask-based web application for classifying gastrointestinal endoscopy images using AI. The app supports patient image uploads for automated classification of GI tract conditions, doctor messaging, and admin user management. It can identify various GI conditions including polyps, esophagitis, ulcerative colitis, and normal structures like cecum, pylorus, and z-line.

## Features

- **Role-Based Authentication**: Separate dashboards for Patients, Doctors, and Admins.
- **Image Diagnosis**: Upload medical images for AI classification using TensorFlow/Keras.
- **Grad-CAM Visualization**: Explainable AI with heatmap overlays on predictions.
- **Messaging System**: Doctors can send messages to patients.
- **Admin Dashboard**: View all users and delete accounts.
- **Prediction History**: Patients can view their diagnosis history.

## Technology Stack

- **Backend**: Flask, SQLAlchemy, Flask-Login, Flask-WTF
- **AI/ML**: TensorFlow, Keras, OpenCV (for Grad-CAM)
- **Frontend**: HTML, CSS, JavaScript
- **Database**: SQLite
- **Image Processing**: Pillow (PIL)

## Installation

1. Clone the repository:
   ```
   git clone <repository-url>
   cd <project-directory>
   ```

2. Create a virtual environment:
   ```
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

4. Place the pre-trained model file `kvasir_model.h5` in the project root.

5. Run the application:
   ```
   python app.py
   ```

6. Open your browser and go to `http://127.0.0.1:5000`.

## Usage

### Default Accounts

- **Admin**:
  - Email: `admin@example.com`
  - Username: `admin`
  - Password: `admin123`

- **Sample Patient**:
  - Email: `patient@example.com`
  - Username: `patient1`
  - Password: `patient123`

- **Sample Doctor**:
  - Email: `doctor@example.com`
  - Username: `doctor1`
  - Password: `doctor123`

### Patient Dashboard

- Login as a patient.
- Upload medical images for diagnosis.
- View prediction results with Grad-CAM heatmaps.
- See diagnosis history.

### Doctor Dashboard

- Login as a doctor.
- View all patients and their diagnosis history.
- Send messages to patients.

### Admin Dashboard

- Login as admin.
- View all registered users.
- Delete user accounts.

## Model Details

- **Model File**: `kvasir_model.h5`
- **Classes**: ['dyed-lifted-polyps', 'dyed-resection-margins', 'esophagitis', 'normal-cecum', 'normal-pylorus', 'normal-z-line', 'polyps', 'ulcerative-colitis']
- **Input**: Images resized to (224, 224)
- **Output**: Probability distribution over 8 classes

## Database Schema

- **User Table**:
  - id (Integer, Primary Key)
  - username (String, Unique)
  - email (String, Unique)
  - password (String)
  - role (String: 'patient', 'doctor', 'admin')

- **Prediction Table**:
  - id (Integer, Primary Key)
  - prediction (String)
  - date_posted (DateTime)
  - user_id (Foreign Key to User)

- **Message Table**:
  - id (Integer, Primary Key)
  - content (Text)
  - date_posted (DateTime)
  - sender_id (Foreign Key to User)
  - receiver_id (Foreign Key to User)

## API Endpoints

- `GET /`: Redirect to login
- `GET /login`: Login page
- `POST /login`: Handle login
- `GET /register`: Registration page
- `POST /register`: Handle registration
- `GET /logout`: Logout
- `GET /home`: Redirect to appropriate dashboard
- `GET /dashboard`: Patient dashboard
- `POST /dashboard`: Handle image upload and prediction
- `GET /doctor_dashboard`: Doctor dashboard
- `GET /admin_dashboard`: Admin dashboard
- `POST /delete_user/<user_id>`: Delete user (admin only)
- `GET /send_message/<patient_id>`: Send message form
- `POST /send_message/<patient_id>`: Send message

## Contributing

1. Fork the repository.
2. Create a feature branch.
3. Make changes and test.
4. Submit a pull request.

## License

This project is licensed under the MIT License.

## Disclaimer

This application is for educational purposes only. It should not be used for actual medical diagnosis. Consult with qualified medical professionals for real diagnoses.
