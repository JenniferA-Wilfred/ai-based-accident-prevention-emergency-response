# Guardian AI - Driver Safety Monitoring

An AI app that watches if you're getting drowsy while driving, detects erratic behavior, and monitors heart rate. If something goes wrong, it automatically notifies emergency contacts and finds the nearest hospital.

## What it does

- **Drowsiness Detection** - Uses your webcam to detect if your eyes are closing
- **Detects Drunk Driving** - Tracks head movement to spot if you're acting impaired
- **Heart Rate Monitoring** - Grabs data from your smartwatch via Google Fit
- **GPS Tracking** - Knows where you are (smartwatch, browser, or fallback)
- **Hospital Finder** - Automatically locates nearest hospitals in emergencies
- **SMS Alerts** - Sends messages to your emergency contacts when needed
- **Dashboard** - Simple web interface to see what's happening in real-time
- **Logging** - Keeps records of everything that happens

## What you need

- Python 3.8+
- A working webcam
- Internet (for the APIs)
- Google Fit account (optional - it'll simulate data if you don't have it)
- Twilio account (if you want SMS alerts)

## Get started

1. **Clone it:**
   ```bash
   git clone <repository-url>
   cd Accident Prevention Project
   ```

2. **Virtual environment** (optional but recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # Windows: venv\Scripts\activate
   ```

3. **Install packages:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up your credentials** - Edit `.env` with:
   - Your Twilio SID & token
   - Your Twilio phone number
   - Emergency contact number
   - Google Client ID (if using real heart rate data)

   And update `credentials.json` with your Google OAuth stuff from [Google Cloud Console](https://console.cloud.google.com/)

5. **Run it:**
   ```bash
   python app.py
   ```

6. **Open it:**
   Go to `http://localhost:5000` in your browser

## Setting up the APIs

**Google Fit** - Gets your heart rate from smartwatch or phone
- Optional - app works fine in simulation mode without it
- Grab credentials from [Google Cloud Console](https://console.cloud.google.com/)
- Put them in `credentials.json`

**Twilio** - Sends SMS alerts
- Get your account at [Twilio](https://www.twilio.com/)
- Add your SID, token, and phone number to `.env`

## How to use it

1. Start the app and it immediately begins watching
2. Open the dashboard to see what's happening
3. The app stays quiet when everything's normal
4. If you're drowsy: 3-second warning, then emergency mode kicks in
5. If your heart rate spikes or you're moving erratically: instant emergency mode
6. After 12 seconds in emergency, it sends an SMS alert
7. Click "I'm Safe" if it's a false alarm

## Folder structure

```
.
├── app.py                 # Main Flask app
├── database.py            # Database stuff
├── requirements.txt       # Dependencies
├── credentials.json       # Google OAuth (add your credentials)
├── .env                   # Config (add your API keys)
├── modules/
│   ├── drowsiness.py      # Eye tracking
│   ├── alcohol_simulation.py  # Head movement detection
│   ├── health_api.py      # Google Fit integration
│   ├── gps.py             # Location handling
│   ├── emergency.py       # Emergency logic
│   └── hospital.py        # Hospital finder
├── templates/
│   └── index.html         # The dashboard
├── static/
│   └── style.css          # Dashboard styling
└── reports/               # Logs and reports
```

## How the detection works

**Drowsiness path:**
- Eyes closed for 3+ seconds → warning (DANGER mode)
- Keep going → full alert (EMERGENCY mode)  
- Still going for 12 seconds → SMS sent (SOS mode)

**Drunk/bad heart rate:**
- Detected instantly → straight to alert (EMERGENCY mode)
- 12 seconds later → SMS sent (SOS mode)

## Database

Everything gets logged to SQLite:
- When it happened
- Heart rate
- If you were drowsy
- Drunk/erratic movement detected
- Your location
- What alarms went off

## If something breaks

It's pretty resilient:
- If an API goes down, it switches to simulation mode
- Camera dies? It restarts automatically
- API calls are rate-limited so you don't get banned
- Errors are logged so you can see what went wrong

## Security stuff

- Don't commit your real credentials (they're in `.gitignore` for a reason)
- All secrets go in `.env` and `credentials.json` - never hardcode them
- Rotate your API keys every now and then
- Review the database logs if you're worried about privacy

## Contributing

Found a bug? Have an idea? Just:
1. Fork it
2. Make a branch: `git checkout -b feature/your-thing`
3. Commit: `git commit -am 'Add your thing'`
4. Push: `git push origin feature/your-thing`
5. Open a pull request

## License

MIT - do whatever you want with it

## Heads up

This is for safety, but don't rely on it alone. It's a tool to help, not a replacement for actually paying attention to the road. Use common sense and follow traffic laws.
