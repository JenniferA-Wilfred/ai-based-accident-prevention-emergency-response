import os
os.environ.setdefault('PYTHONIOENCODING', 'utf-8')
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass
from flask import Flask, render_template, Response, jsonify, request, redirect, session, url_for
import time
import cv2
import threading
import database

from modules.drowsiness import DrowsinessDetector
from modules.alcohol_simulation import AlcoholDetector
from modules.health_api import HealthAPI
from modules.gps import GPSHandler
from modules.emergency import EmergencyManager
from modules.hospital import HospitalLookup

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'change-me-in-production')


database.init_db()


d_detector = DrowsinessDetector()
a_detector = AlcoholDetector()

health = HealthAPI(simulation_mode=False)

gps = GPSHandler(health)

emergency = EmergencyManager()

hospital_finder = HospitalLookup()


state = {
    "nearest_hospitals": [],
    "last_hospital_lookup": 0,
    "restart_camera": False
}

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/oauth_login')
def oauth_login():
    from google_auth_oauthlib.flow import Flow
    import os
    os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'  

    flow = Flow.from_client_secrets_file(
        'credentials.json',
        scopes=[
            'https://www.googleapis.com/auth/fitness.body.read',
            'https://www.googleapis.com/auth/fitness.heart_rate.read',
        ],
        redirect_uri='http://localhost:5000/callback'
    )
    authorization_url, state = flow.authorization_url(
        access_type='offline',
        prompt='consent',
        include_granted_scopes='true'
    )
    session['oauth_state'] = state
    return redirect(authorization_url)


@app.route('/callback')
def oauth_callback():
    from google_auth_oauthlib.flow import Flow
    import os
    os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'

    try:
        flow = Flow.from_client_secrets_file(
            'credentials.json',
            scopes=[
                'https://www.googleapis.com/auth/fitness.body.read',
                'https://www.googleapis.com/auth/fitness.heart_rate.read',
            ],
            state=session.get('oauth_state'),
            redirect_uri='http://localhost:5000/callback'
        )
        flow.fetch_token(authorization_response=request.url)
        creds = flow.credentials
        health.connect_from_credentials(creds)
        return redirect('/?oauth=success')
    except Exception as e:
        print(f"[OAUTH ERROR] {e}")
        return redirect('/?oauth=error')


class ThreadedCamera:
    """Thread-safe camera frame capture with dedicated thread."""
    def __init__(self, src=0):
        self.capture = cv2.VideoCapture(src, cv2.CAP_DSHOW)
        self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self.status, self.frame = self.capture.read()
        self.started = False
        self.read_lock = threading.Lock()

    def start(self):
        if self.started:
            return self
        self.started = True
        self.thread = threading.Thread(target=self.update, daemon=True)
        self.thread.start()
        return self

    def update(self):
        while self.started:
            grabbed, frame = self.capture.read()
            with self.read_lock:
                self.status = grabbed
                self.frame = frame

    def read(self):
        with self.read_lock:
            status = self.status
            frame = self.frame.copy() if self.frame is not None else None
        return status, frame

    def release(self):
        self.started = False
        self.capture.release()

def gen_video():

    camera = ThreadedCamera(0).start()

    while True:

        time.sleep(0.03)

        if state.get("restart_camera", False):
            print("\n[SYSTEM] Restarting Webcam Session...")
            camera.release()
            camera = ThreadedCamera(0).start()
            state["restart_camera"] = False
            print("[SYSTEM] Camera session reset and recording resumed.")

        success, frame = camera.read()

        if not success or frame is None:
            continue


        _, drowsy_status, ear, face_landmarks = d_detector.process_frame(frame)

        if face_landmarks:
            h, w, _ = frame.shape
            a_detector.process_face(face_landmarks, w, h)

        alc_status = a_detector.status

        ret, buffer = cv2.imencode('.jpg', frame)

        frame_bytes = buffer.tobytes()

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')


@app.route('/video_feed')
def video_feed():
    return Response(gen_video(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')


@app.route('/update_gps', methods=['POST'])
def update_gps():

    data = request.json

    lat = data.get("lat")
    lon = data.get("lon")

    if lat and lon:
        gps.update_browser_location(lat, lon)

    return jsonify({"status": "ok"})

@app.route('/get_status')
def get_status():

    current_time = time.time()

    hr = health.get_heart_rate()


    lat, lon = gps.get_current_location()


    drowsy_status = d_detector.status
    alcohol_status = a_detector.status

 
    is_drowsy = (drowsy_status == "DROWSY")
    is_alcohol = (alcohol_status == "Yes")
    is_hr_abnormal = (hr < 50 or hr > 120) if hr != 0 else False


    emergency_data = emergency.check_and_trigger(is_drowsy, is_alcohol, is_hr_abnormal)

    current_state = emergency_data["state"]
    countdown = emergency_data["countdown"]
    
    alarm_active = (current_state == "DANGER")
    triggered = (current_state in ["EMERGENCY", "SOS"])
    sos_mode = (current_state == "SOS")


    if lat and lon and (current_time - state["last_hospital_lookup"] > 20):

        try:
            state["nearest_hospitals"] = hospital_finder.find_nearest_hospitals(lat, lon)

            state["last_hospital_lookup"] = current_time

        except Exception as e:
            print("Hospital lookup error:", e)

    database.log_event(
        heart_rate=hr,
        drowsy_status=drowsy_status,
        alcohol_status=alcohol_status,
        alarm_triggered=alarm_active,
        emergency_activated=triggered,
        latitude=lat,
        longitude=lon
    )

    if sos_mode and not state.get("sos_logged"):
        
        sos_lat, sos_lon = lat, lon
        sw_lat, sw_lon = gps.get_smartwatch_location()
        if sw_lat is not None and sw_lon is not None:
            sos_lat, sos_lon = sw_lat, sw_lon
            
        if sos_lat and sos_lon:
            sos_link = f"https://maps.google.com/?q={sos_lat},{sos_lon}"
            print(f"\n==============================================")
            print(f"[SOS EMERGENCY ACTIVATED - INSTANT TRANSMISSION]")
            print(f"==============================================")
            print(f"- Calling Contacts: {emergency.emergency_contact}")
            print(f"- Exact Smartwatch GPS Shared: {sos_lat}, {sos_lon}")
            print(f"- Live Maps Link: {sos_link}")
            print(f"- Notifying: Nearest Hospitals & Ambulance Services")
            print(f"==============================================\n")
            
            emergency.send_sms(f"Guardian AI EMERGENCY ALERT: Driver unresponsive. Immediate assistance needed. Location: {sos_link}")
            
            state["sos_logged"] = True
    elif not sos_mode:
        state["sos_logged"] = False

    return jsonify({

        "heart_rate": hr,
        "hr_danger": (hr < 50 or hr > 120),

        "drowsy_status": drowsy_status,
        "alcohol_status": alcohol_status,

        "current_ear": getattr(d_detector, "current_ear", 0),

        "latitude": lat,
        "longitude": lon,

        "alarm_active": alarm_active,
        "alarm_countdown": countdown,
        "emergency_triggered": triggered,

        "nearest_hospitals": state["nearest_hospitals"],

        "emergency_state": current_state,
        "danger_type": emergency_data["danger_type"],
        "sos_mode": sos_mode,
        "alarm_countdown": countdown,

        "simulation_mode": health.simulation_mode,
        "sync_status": health.sync_status
    })


@app.route('/im_safe', methods=['POST'])
def im_safe():
    emergency.reset_to_safe()
    d_detector.reset()
    a_detector.reset()
    state["restart_camera"] = True
    print("\n[SYSTEM] Emergency Cancelled. Monitoring Resumed.")
    return jsonify({"status": "safe"})


@app.route('/toggle_simulation', methods=['POST'])
def toggle_simulation():

    data = request.get_json()

    should_sim = data.get("simulationActive", True)

    health.simulation_mode = should_sim

    return jsonify({
        "status": "toggled",
        "simulation_mode": health.simulation_mode
    })


if __name__ == '__main__':
    # Disabling reloader to prevent thread duplication and auth issues
    app.run(debug=True, port=5000, use_reloader=False)